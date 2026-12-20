from decimal import Decimal
from django.db.models import OuterRef, Subquery
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from .models import PlatformManagerAccount, CommissionRule, CommissionCharge, SubscriptionPlan, DiscountCode, CommercialAuditLog, ManagerDecision, ManagerDecisionVote, ManagerEquityTransferRequest, ManagerEquityOpeningProposal, EquityHolder, EquityLedgerEntry, FinancialAccount, FinancialTransaction, FinancialLedgerEntry
from .permissions import IsPlatformManager
from .serializers import PlatformManagerAccountSerializer, CommissionRuleSerializer, CommissionChargeSerializer, SubscriptionPlanSerializer, DiscountCodeSerializer, ManagerDecisionSerializer, ManagerEquityTransferRequestSerializer, ManagerEquityOpeningProposalSerializer, EquityHolderSerializer, EquityLedgerEntrySerializer, FinancialAccountSerializer, FinancialTransactionSerializer, FinancialLedgerEntrySerializer, ManagerCommissionPayoutRequestSerializer, EmployeeSalaryExpenseSerializer


def _redact_audit_value(value):
    """Remove credentials and personal/financial identifiers from audit API output."""
    sensitive = ("password", "token", "secret", "iban", "bank_account", "card_number", "account_number",
                 "phone", "email", "national_id", "national_identifier", "identity_number",
                 "recipient_identifier", "identifier", "authorization")
    if isinstance(value, dict):
        return {
            key: ("[محافظت‌شده]" if any(part in str(key).lower() for part in sensitive)
                  else _redact_audit_value(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_audit_value(item) for item in value]
    return value


def _audit(actor, action, entity_type, entity_id, after_data, before_data=None):
    CommercialAuditLog.objects.create(
        actor=actor, action=action, entity_type=entity_type, entity_id=str(entity_id),
        before_data=before_data or {}, after_data=after_data or {},
    )


def _notify_other_managers(actor, title, body, entity_id):
    from apps.notifications.models import Notification
    recipients = PlatformManagerAccount.objects.filter(is_active=True).exclude(user=actor).select_related("user")
    Notification.objects.bulk_create([
        Notification(
            recipient=account.user, actor=actor, notification_type=Notification.Type.SYSTEM,
            title=title[:180], body=body[:500], target_type="commercial_settings",
            target_id=str(entity_id)[:80],
        )
        for account in recipients
    ])


def _require_two_active_managers():
    managers = list(PlatformManagerAccount.objects.filter(is_active=True).select_related("user").order_by("slot"))
    if len(managers) < 2:
        raise ValidationError("برای عملیات مدیریتی حساس، دست‌کم دو حساب مدیر کل فعال لازم است.")
    return managers


class PlatformManagerMeView(APIView):
    permission_classes = [IsPlatformManager]

    def get(self, request):
        account = PlatformManagerAccount.objects.select_related("user").get(user=request.user, is_active=True)
        others = PlatformManagerAccount.objects.filter(is_active=True).select_related("user").order_by("slot")
        return Response({"me": PlatformManagerAccountSerializer(account).data,
                         "managers": PlatformManagerAccountSerializer(others, many=True).data})


class CommissionRuleListCreateView(generics.ListCreateAPIView):
    serializer_class = CommissionRuleSerializer
    permission_classes = [IsPlatformManager]
    queryset = CommissionRule.objects.select_related("created_by").all()

    def get_queryset(self):
        queryset = super().get_queryset()
        scope = self.request.query_params.get("scope")
        category = self.request.query_params.get("category")
        if scope:
            queryset = queryset.filter(scope=scope.strip().lower())
        if category:
            queryset = queryset.filter(category=category.strip().lower())
        return queryset

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "commission.created", "commission_rule", instance.public_id,
               CommissionRuleSerializer(instance).data)
        _notify_other_managers(self.request.user, "تغییر نرخ پورسانت",
                               f"{instance.get_scope_display()} / {instance.category}: {instance.rate_percent}٪", instance.public_id)



class CommissionChargeLedgerView(generics.ListAPIView):
    """Manager-only, read-only ledger of assessed commission snapshots."""
    serializer_class = CommissionChargeSerializer
    permission_classes = [IsPlatformManager]
    queryset = CommissionCharge.objects.select_related("rule").all()

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field in ("scope", "category", "currency", "target_type"):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value.strip().lower() if field != "currency" else value.strip().upper()})
        return queryset


class CommissionAllocationReconcileView(APIView):
    """Retry commission allocations after the ownership register has been corrected."""
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    permission_classes = [IsPlatformManager]

    def post(self, request):
        from .services import retry_pending_commission_allocations
        raw_limit = request.data.get("limit", 100)
        try:
            limit = int(raw_limit)
        except (TypeError, ValueError):
            raise ValidationError({"limit": "تعداد باید عدد صحیح باشد."})
        if isinstance(raw_limit, bool) or not 1 <= limit <= 500:
            raise ValidationError({"limit": "تعداد باید بین ۱ تا ۵۰۰ باشد."})
        result = retry_pending_commission_allocations(limit=limit)
        _audit(
            request.user, "commission.allocation_reconciled", "commission_allocation",
            "batch", result,
        )
        return Response(result)


class SubscriptionPlanListCreateView(generics.ListCreateAPIView):
    serializer_class = SubscriptionPlanSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsPlatformManager()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        qs = SubscriptionPlan.objects.select_related("created_by").filter(is_active=True)
        if self.request.user.is_authenticated and PlatformManagerAccount.objects.filter(user=self.request.user, is_active=True).exists():
            return SubscriptionPlan.objects.select_related("created_by").all()
        latest = SubscriptionPlan.objects.filter(
            code=OuterRef("code"), effective_at__lte=timezone.now()
        ).order_by("-effective_at", "-created_at").values("pk")[:1]
        return qs.filter(pk=Subquery(latest), is_active=True)

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "subscription_plan.created", "subscription_plan", instance.public_id,
               SubscriptionPlanSerializer(instance).data)
        _notify_other_managers(self.request.user, "نسخه جدید تنظیمات اشتراک",
                               f"{instance.title}: {instance.amount} {instance.currency}", instance.public_id)


class DiscountCodeListCreateView(generics.ListCreateAPIView):
    serializer_class = DiscountCodeSerializer
    permission_classes = [IsPlatformManager]
    queryset = DiscountCode.objects.select_related("created_by").prefetch_related("redemptions").all()

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        _audit(self.request.user, "discount_code.created", "discount_code", instance.public_id,
               DiscountCodeSerializer(instance).data)
        _notify_other_managers(self.request.user, "کد تخفیف جدید ایجاد شد", instance.code, instance.public_id)


class DiscountCodeDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = DiscountCodeSerializer
    permission_classes = [IsPlatformManager]
    lookup_field = "public_id"
    queryset = DiscountCode.objects.select_related("created_by").prefetch_related("redemptions").all()

    def perform_update(self, serializer):
        instance = self.get_object()
        before = DiscountCodeSerializer(instance).data
        updated = serializer.save()
        _audit(self.request.user, "discount_code.updated", "discount_code", updated.public_id,
               DiscountCodeSerializer(updated).data, before)
        _notify_other_managers(self.request.user, "کد تخفیف تغییر کرد", updated.code, updated.public_id)


class CommercialAuditListView(generics.ListAPIView):
    permission_classes = [IsPlatformManager]
    queryset = CommercialAuditLog.objects.select_related("actor").all()

    def list(self, request, *args, **kwargs):
        rows = self.get_queryset()[:200]
        return Response([{"public_id": str(row.public_id), "actor": row.actor.display_name or row.actor.username,
                          "action": row.action, "entity_type": row.entity_type,
                          "entity_id": row.entity_id, "before": _redact_audit_value(row.before_data),
                          "after": _redact_audit_value(row.after_data), "created_at": row.created_at}
                         for row in rows])



class ManagerDecisionListCreateView(generics.ListCreateAPIView):
    serializer_class = ManagerDecisionSerializer
    permission_classes = [IsPlatformManager]
    queryset = ManagerDecision.objects.select_related("created_by", "created_by__user").prefetch_related("votes", "votes__manager")

    def perform_create(self, serializer):
        _require_two_active_managers()
        manager = PlatformManagerAccount.objects.get(user=self.request.user, is_active=True)
        decision = serializer.save(created_by=manager)
        _audit(self.request.user, "manager_decision.created", "manager_decision", decision.public_id,
               ManagerDecisionSerializer(decision).data)
        _notify_other_managers(self.request.user, "موضوع جدید برای رأی‌گیری",
                               decision.title, decision.public_id)


class ManagerDecisionVoteView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    permission_classes = [IsPlatformManager]

    def post(self, request, public_id):
        manager = PlatformManagerAccount.objects.get(user=request.user, is_active=True)
        choice = str(request.data.get("choice", "")).strip().lower()
        comment = str(request.data.get("comment", "")).strip()
        if choice not in ManagerDecisionVote.Choice.values:
            raise ValidationError({"choice": "گزینه رأی معتبر نیست."})
        if len(comment) > 1000:
            raise ValidationError({"comment": "توضیح رأی حداکثر ۱۰۰۰ نویسه است."})
        from django.db import transaction
        with transaction.atomic():
            decision = ManagerDecision.objects.select_for_update().filter(public_id=public_id).first()
            if not decision:
                raise ValidationError("موضوع رأی‌گیری پیدا نشد.")
            now = timezone.now()
            if decision.status != ManagerDecision.Status.OPEN or now < decision.opens_at or now >= decision.closes_at:
                raise ValidationError("مهلت رأی‌گیری فعال نیست.")
            vote, created = ManagerDecisionVote.objects.update_or_create(
                decision=decision, manager=manager,
                defaults={"choice": choice, "weight_snapshot": manager.voting_weight, "comment": comment},
            )
            _audit(request.user, "manager_decision.vote_cast", "manager_decision", decision.public_id,
                   {"choice": choice, "weight": str(vote.weight_snapshot)})
        other = PlatformManagerAccount.objects.filter(is_active=True).exclude(pk=manager.pk).select_related("user")
        from apps.notifications.models import Notification
        Notification.objects.bulk_create([
            Notification(
                recipient=item.user, actor=request.user, notification_type=Notification.Type.SYSTEM,
                title="رأی جدید در تصمیم مدیریتی", body=decision.title[:500],
                target_type="manager_decision", target_id=str(decision.public_id),
            ) for item in other
        ])
        return Response(ManagerDecisionSerializer(decision).data)


class ManagerDecisionFinalizeView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    permission_classes = [IsPlatformManager]

    def post(self, request, public_id):
        from decimal import Decimal
        from django.db import transaction
        with transaction.atomic():
            decision = ManagerDecision.objects.select_for_update().filter(public_id=public_id).first()
            if not decision:
                raise ValidationError("موضوع رأی‌گیری پیدا نشد.")
            if decision.status != ManagerDecision.Status.OPEN:
                return Response(ManagerDecisionSerializer(decision).data)
            active = _require_two_active_managers()
            votes = list(decision.votes.select_related("manager"))
            all_voted = len({vote.manager_id for vote in votes}) >= len(active)
            if timezone.now() < decision.closes_at and not all_voted:
                raise ValidationError("پیش از پایان مهلت، تا ثبت رأی همه مدیران امکان نهایی‌سازی وجود ندارد.")
            total_weight = sum((item.voting_weight for item in active), Decimal("0"))
            yes_weight = sum((vote.weight_snapshot for vote in votes if vote.choice == ManagerDecisionVote.Choice.YES), Decimal("0"))
            no_weight = sum((vote.weight_snapshot for vote in votes if vote.choice == ManagerDecisionVote.Choice.NO), Decimal("0"))
            cast_weight = sum((vote.weight_snapshot for vote in votes), Decimal("0"))
            quorum = (cast_weight * Decimal("100") / total_weight) if total_weight else Decimal("0")
            quorum_met = quorum >= decision.quorum_percent
            if decision.approval_mode == ManagerDecision.ApprovalMode.BOTH:
                approved = quorum_met and all(
                    any(v.manager_id == manager.pk and v.choice == ManagerDecisionVote.Choice.YES for v in votes)
                    for manager in active
                )
            elif decision.approval_mode == ManagerDecision.ApprovalMode.EITHER:
                approved = quorum_met and yes_weight > 0
            else:
                decisive = yes_weight + no_weight
                approval_ratio = (yes_weight * Decimal("100") / decisive) if decisive else Decimal("0")
                approved = quorum_met and decisive > 0 and approval_ratio >= decision.pass_percent
            decision.status = ManagerDecision.Status.APPROVED if approved else (
                ManagerDecision.Status.REJECTED if quorum_met else ManagerDecision.Status.EXPIRED
            )
            decision.finalized_at = timezone.now()
            decision.result_summary = {
                "total_weight": str(total_weight), "cast_weight": str(cast_weight),
                "yes_weight": str(yes_weight), "no_weight": str(no_weight),
                "quorum_percent": str(quorum), "quorum_met": quorum_met,
                "approval_mode": decision.approval_mode,
            }
            decision.save(update_fields=["status", "finalized_at", "result_summary"])
            _audit(request.user, "manager_decision.finalized", "manager_decision", decision.public_id,
                   {"status": decision.status, **decision.result_summary})
        _notify_other_managers(request.user, "نتیجه رأی‌گیری مدیران",
                               f"{decision.title}: {decision.get_status_display()}", decision.public_id)
        return Response(ManagerDecisionSerializer(decision).data)



class ManagerEquityTransferRequestListCreateView(generics.ListCreateAPIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    serializer_class = ManagerEquityTransferRequestSerializer
    permission_classes = [IsPlatformManager]
    queryset = ManagerEquityTransferRequest.objects.select_related(
        "from_manager", "from_manager__user", "reviewed_by", "reviewed_by__user",
        "recipient_holder", "recipient_manager", "recipient_manager__user"
    ).all()

    def perform_create(self, serializer):
        from django.db import transaction
        from decimal import Decimal
        _require_two_active_managers()
        with transaction.atomic():
            manager = PlatformManagerAccount.objects.select_for_update().get(user=self.request.user, is_active=True)
            from django.db.models import Sum
            reserved = ManagerEquityTransferRequest.objects.filter(
                from_manager=manager, status=ManagerEquityTransferRequest.Status.PENDING
            ).aggregate(total=Sum("equity_percent"))["total"] or 0
            if manager.equity_percent - reserved < serializer.validated_data["equity_percent"]:
                raise ValidationError({"equity_percent": "با احتساب درخواست‌های در انتظار، موجودی سهام مدیر برای این انتقال کافی نیست."})
            recipient_manager = serializer.validated_data.get("recipient_manager")
            holder = None
            if recipient_manager:
                if not serializer.validated_data.get("recipient_name"):
                    serializer.validated_data["recipient_name"] = recipient_manager.user.display_name or recipient_manager.user.username
                if recipient_manager.pk == manager.pk:
                    raise ValidationError({"recipient_manager": "انتقال سهم به خودتان مجاز نیست."})
                if not recipient_manager.is_active:
                    raise ValidationError({"recipient_manager": "حساب مدیر مقصد فعال نیست."})
            else:
                identifier = serializer.validated_data["recipient_identifier"]
                holder, _ = EquityHolder.objects.get_or_create(
                    identifier=identifier,
                    defaults={"name": serializer.validated_data["recipient_name"]},
                )
                if holder.name != serializer.validated_data["recipient_name"]:
                    raise ValidationError({"recipient_identifier": "این شناسه قبلاً با نام سهام‌دار دیگری ثبت شده است."})
            request_obj = serializer.save(
                from_manager=manager, recipient_holder=holder,
                recipient_manager=recipient_manager,
            )
        _audit(self.request.user, "manager_equity_transfer.requested", "manager_equity_transfer",
               request_obj.public_id, ManagerEquityTransferRequestSerializer(request_obj).data)
        _notify_other_managers(self.request.user, "درخواست انتقال سهام مدیر",
                               f"{request_obj.recipient_name} - {request_obj.equity_percent}٪", request_obj.public_id)


class ManagerEquityTransferReviewView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    permission_classes = [IsPlatformManager]

    def post(self, request, public_id):
        _require_two_active_managers()
        manager = PlatformManagerAccount.objects.get(user=request.user, is_active=True)
        decision = str(request.data.get("decision", "")).strip().lower()
        note = str(request.data.get("review_note", "")).strip()
        if decision not in ("approve", "reject"):
            raise ValidationError({"decision": "تصمیم باید approve یا reject باشد."})
        if len(note) > 1000:
            raise ValidationError({"review_note": "توضیح حداکثر ۱۰۰۰ نویسه است."})
        from django.db import transaction
        with transaction.atomic():
            transfer = ManagerEquityTransferRequest.objects.select_for_update().select_related("from_manager", "recipient_holder", "recipient_manager").filter(public_id=public_id).first()
            if not transfer:
                raise ValidationError("درخواست انتقال سهام پیدا نشد.")
            if transfer.from_manager_id == manager.pk:
                raise PermissionDenied("مدیر درخواست‌دهنده نمی‌تواند درخواست خودش را تأیید یا رد کند.")
            if transfer.status != ManagerEquityTransferRequest.Status.PENDING:
                raise ValidationError("این درخواست قبلاً بررسی شده است.")
            if decision == "approve":
                source = PlatformManagerAccount.objects.select_for_update().get(pk=transfer.from_manager_id)
                amount = transfer.equity_percent
                if source.equity_percent < amount:
                    raise ValidationError("موجودی سهام مدیر برای تکمیل انتقال کافی نیست.")
                source_before = source.equity_percent
                source.equity_percent = source_before - amount
                source.save(update_fields=["equity_percent", "updated_at"])
                if transfer.recipient_manager_id:
                    recipient = PlatformManagerAccount.objects.select_for_update().get(pk=transfer.recipient_manager_id)
                    if recipient.pk == source.pk or not recipient.is_active:
                        raise ValidationError("حساب مدیر مقصد برای دریافت سهام معتبر نیست.")
                    recipient_before = recipient.equity_percent
                    if recipient_before + amount > 100:
                        raise ValidationError("مجموع سهام مدیر مقصد نمی‌تواند از ۱۰۰ درصد بیشتر شود.")
                    recipient.equity_percent = recipient_before + amount
                    recipient.save(update_fields=["equity_percent", "updated_at"])
                    EquityLedgerEntry.objects.create(
                        manager=recipient, entry_type=EquityLedgerEntry.EntryType.TRANSFER_IN,
                        amount_percent=amount, balance_before=recipient_before, balance_after=recipient.equity_percent,
                        transfer_request=transfer, source_manager=source,
                        source_balance_before=source_before, source_balance_after=source.equity_percent,
                        actor=request.user,
                    )
                else:
                    if not transfer.recipient_holder_id:
                        raise ValidationError("این درخواست قدیمی به پرونده سهام‌دار متصل نیست؛ درخواست جدید ثبت کنید.")
                    holder = EquityHolder.objects.select_for_update().get(pk=transfer.recipient_holder_id)
                    holder_before = holder.equity_percent
                    if holder_before + amount > 100:
                        raise ValidationError("مجموع سهام دریافت‌کننده نمی‌تواند از ۱۰۰ درصد بیشتر شود.")
                    holder.equity_percent = holder_before + amount
                    holder.save(update_fields=["equity_percent", "updated_at"])
                    EquityLedgerEntry.objects.create(
                        holder=holder, entry_type=EquityLedgerEntry.EntryType.TRANSFER_IN,
                        amount_percent=amount, balance_before=holder_before, balance_after=holder.equity_percent,
                        transfer_request=transfer, source_manager=source,
                        source_balance_before=source_before, source_balance_after=source.equity_percent,
                        actor=request.user,
                    )
            transfer.status = (
                ManagerEquityTransferRequest.Status.APPROVED if decision == "approve"
                else ManagerEquityTransferRequest.Status.REJECTED
            )
            transfer.reviewed_by = manager
            transfer.review_note = note
            transfer.reviewed_at = timezone.now()
            transfer.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])
            _audit(request.user, "manager_equity_transfer.reviewed", "manager_equity_transfer",
                   transfer.public_id, ManagerEquityTransferRequestSerializer(transfer).data)
        from apps.notifications.models import Notification
        Notification.objects.create(
            recipient=transfer.from_manager.user, actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="نتیجه بررسی درخواست انتقال سهام",
            body=f"{transfer.recipient_name}: {transfer.get_status_display()}",
            target_type="manager_equity_transfer", target_id=str(transfer.public_id),
        )
        return Response(ManagerEquityTransferRequestSerializer(transfer).data)





class ManagerEquityOpeningProposalListCreateView(generics.ListCreateAPIView):
    serializer_class = ManagerEquityOpeningProposalSerializer
    permission_classes = [IsPlatformManager]

    def get_queryset(self):
        return ManagerEquityOpeningProposal.objects.select_related(
            "proposed_by", "reviewed_by"
        ).all()

    def perform_create(self, serializer):
        managers = _require_two_active_managers()
        if len(managers) != 2:
            raise ValidationError("پیشنهاد سهام اولیه فقط برای دو مدیر مؤسس است؛ مدیران بعدی از مسیر انتصاب جداگانه اضافه می‌شوند.")
        manager = PlatformManagerAccount.objects.get(user=self.request.user, is_active=True)
        if ManagerEquityOpeningProposal.objects.filter(
            status=ManagerEquityOpeningProposal.Status.APPROVED
        ).exists():
            raise ValidationError("سهام اولیه قبلاً ثبت شده است؛ تغییرات بعدی باید از مسیر انتقال سهام انجام شود.")
        if ManagerEquityOpeningProposal.objects.filter(
            status=ManagerEquityOpeningProposal.Status.PENDING
        ).exists():
            raise ValidationError("یک پیشنهاد تعیین سهام اولیه در انتظار بررسی است.")
        if any(account.equity_percent != 0 for account in managers) or EquityLedgerEntry.objects.filter(
            entry_type=EquityLedgerEntry.EntryType.OPENING_BALANCE
        ).exists():
            raise ValidationError("به دلیل وجود سابقه سهام، ثبت مجدد سهام اولیه مجاز نیست.")
        proposal = serializer.save(proposed_by=manager)
        _audit(self.request.user, "manager_equity_opening.proposed", "manager_equity_opening",
               proposal.public_id, ManagerEquityOpeningProposalSerializer(proposal).data)
        _notify_other_managers(
            self.request.user, "پیشنهاد تعیین سهام اولیه مدیران",
            f"مدیر اول: {proposal.manager_one_percent}%، مدیر دوم: {proposal.manager_two_percent}%",
            proposal.public_id,
        )


class ManagerEquityOpeningReviewView(APIView):
    permission_classes = [IsPlatformManager]

    def post(self, request, public_id):
        managers = _require_two_active_managers()
        if len(managers) != 2:
            raise ValidationError("بررسی سهام اولیه فقط برای دو مدیر مؤسس معتبر است.")
        reviewer = PlatformManagerAccount.objects.get(user=request.user, is_active=True)
        decision = str(request.data.get("decision", "")).strip().lower()
        note = str(request.data.get("review_note", "")).strip()
        if decision not in ("approve", "reject"):
            raise ValidationError({"decision": "تصمیم باید approve یا reject باشد."})
        if len(note) > 1000:
            raise ValidationError({"review_note": "توضیح حداکثر ۱۰۰۰ نویسه است."})

        from django.db import transaction
        with transaction.atomic():
            proposal = ManagerEquityOpeningProposal.objects.select_for_update().select_related(
                "proposed_by", "proposed_by__user"
            ).filter(public_id=public_id).first()
            if not proposal:
                raise ValidationError("پیشنهاد سهام اولیه پیدا نشد.")
            if proposal.proposed_by_id == reviewer.pk:
                raise PermissionDenied("مدیر پیشنهاددهنده نمی‌تواند پیشنهاد خودش را تأیید یا رد کند.")
            if proposal.status != ManagerEquityOpeningProposal.Status.PENDING:
                raise ValidationError("این پیشنهاد قبلاً بررسی شده است.")
            if ManagerEquityOpeningProposal.objects.filter(
                status=ManagerEquityOpeningProposal.Status.APPROVED
            ).exists():
                raise ValidationError("سهام اولیه قبلاً ثبت شده است.")
            locked_managers = {
                item.pk: item for item in PlatformManagerAccount.objects.select_for_update().filter(
                    pk__in=[manager.pk for manager in managers]
                )
            }
            first = locked_managers.get(next(x.pk for x in managers if x.slot == PlatformManagerAccount.Slot.FIRST))
            second = locked_managers.get(next(x.pk for x in managers if x.slot == PlatformManagerAccount.Slot.SECOND))
            if first is None or second is None:
                raise ValidationError("هر دو حساب مدیر باید فعال باشند.")
            if first.equity_percent != 0 or second.equity_percent != 0 or EquityLedgerEntry.objects.filter(
                entry_type=EquityLedgerEntry.EntryType.OPENING_BALANCE
            ).exists():
                raise ValidationError("سهام اولیه قبلاً ثبت شده یا سابقه مالکیت وجود دارد.")
            if decision == "approve":
                for account, amount in (
                    (first, proposal.manager_one_percent),
                    (second, proposal.manager_two_percent),
                ):
                    account.equity_percent = amount
                    account.save(update_fields=["equity_percent", "updated_at"])
                    if amount > 0:
                        EquityLedgerEntry.objects.create(
                            holder=None, manager=account,
                            entry_type=EquityLedgerEntry.EntryType.OPENING_BALANCE,
                            amount_percent=amount, balance_before=Decimal("0.00"),
                            balance_after=amount, actor=request.user,
                        )
                proposal.status = ManagerEquityOpeningProposal.Status.APPROVED
            else:
                proposal.status = ManagerEquityOpeningProposal.Status.REJECTED
            proposal.reviewed_by = reviewer
            proposal.review_note = note
            proposal.reviewed_at = timezone.now()
            proposal.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])
            _audit(request.user, "manager_equity_opening.reviewed", "manager_equity_opening",
                   proposal.public_id, ManagerEquityOpeningProposalSerializer(proposal).data)
        from apps.notifications.models import Notification
        Notification.objects.create(
            recipient=proposal.proposed_by.user, actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="نتیجه بررسی سهام اولیه",
            body=proposal.get_status_display(),
            target_type="manager_equity_opening", target_id=str(proposal.public_id),
        )
        return Response(ManagerEquityOpeningProposalSerializer(proposal).data)


class EquityRegisterView(APIView):
    permission_classes = [IsPlatformManager]

    def get(self, request):
        managers = PlatformManagerAccount.objects.all().select_related("user").order_by("slot")
        holders = EquityHolder.objects.all()
        entries = EquityLedgerEntry.objects.select_related("holder", "source_manager", "manager").all()[:200]
        manager_rows = [{
            "holder_type": "platform_manager",
            "slot": item.get_slot_display(),
            "name": item.user.display_name or item.user.username,
            "equity_percent": str(item.equity_percent),
        } for item in managers]
        holder_rows = [{
            "holder_type": "shareholder",
            **EquityHolderSerializer(item).data,
        } for item in holders]
        return Response({
            "managers": manager_rows,
            "shareholders": holder_rows,
            "ledger": EquityLedgerEntrySerializer(entries, many=True).data,
        })



class FinancialAccountListCreateView(generics.ListCreateAPIView):
    serializer_class = FinancialAccountSerializer
    permission_classes = [IsPlatformManager]

    def get_queryset(self):
        return FinancialAccount.objects.all().order_by("code", "currency")

    def perform_create(self, serializer):
        _require_two_active_managers()
        account = serializer.save(currency=serializer.validated_data.get("currency", "IRR").upper())
        _audit(self.request.user, "financial_account.created", "financial_account",
               account.public_id, FinancialAccountSerializer(account).data)
        _notify_other_managers(self.request.user, "حساب مالی جدید",
                               f"{account.title} ({account.currency})", account.public_id)


class FinancialTransactionListCreateView(generics.ListCreateAPIView):
    serializer_class = FinancialTransactionSerializer
    permission_classes = [IsPlatformManager]

    def get_queryset(self):
        queryset = FinancialTransaction.objects.select_related(
            "account", "initiated_by", "reviewed_by"
        ).all()
        status = self.request.query_params.get("status")
        if status:
            queryset = queryset.filter(status=status)
        account = self.request.query_params.get("account")
        if account:
            queryset = queryset.filter(account__public_id=account)
        return queryset

    def perform_create(self, serializer):
        _require_two_active_managers()
        manager = PlatformManagerAccount.objects.get(user=self.request.user, is_active=True)
        transaction_obj = serializer.save(initiated_by=manager)
        _audit(self.request.user, "financial_transaction.requested", "financial_transaction",
               transaction_obj.public_id, FinancialTransactionSerializer(transaction_obj).data)
        _notify_other_managers(self.request.user, "درخواست تراکنش مالی",
                               f"{transaction_obj.get_direction_display()} - {transaction_obj.amount} {transaction_obj.account.currency}",
                               transaction_obj.public_id)


class FinancialTransactionReviewView(APIView):
    permission_classes = [IsPlatformManager]

    def post(self, request, public_id):
        _require_two_active_managers()
        manager = PlatformManagerAccount.objects.get(user=request.user, is_active=True)
        decision = str(request.data.get("decision", "")).strip().lower()
        note = str(request.data.get("review_note", "")).strip()
        if decision not in ("approve", "reject"):
            raise ValidationError({"decision": "تصمیم باید approve یا reject باشد."})
        if len(note) > 1000:
            raise ValidationError({"review_note": "توضیح حداکثر ۱۰۰۰ نویسه است."})

        from django.db import transaction as db_transaction
        with db_transaction.atomic():
            item = FinancialTransaction.objects.select_for_update().select_related(
                "account", "initiated_by", "initiated_by__user"
            ).filter(public_id=public_id).first()
            if not item:
                raise ValidationError("تراکنش مالی پیدا نشد.")
            if item.initiated_by_id == manager.pk:
                raise PermissionDenied("ثبت‌کننده نمی‌تواند تراکنش مالی خودش را تأیید یا رد کند.")
            if item.status != FinancialTransaction.Status.PENDING:
                raise ValidationError("این تراکنش قبلاً بررسی شده است.")
            if decision == "approve":
                account = FinancialAccount.objects.select_for_update().get(pk=item.account_id)
                if not account.is_active:
                    raise ValidationError("حساب مالی غیرفعال شده است.")
                before = account.balance
                if item.direction == FinancialTransaction.Direction.OUT:
                    if before < item.amount:
                        raise ValidationError("موجودی حساب برای این پرداخت کافی نیست.")
                    after = before - item.amount
                else:
                    after = before + item.amount
                account.balance = after
                account.save(update_fields=["balance", "updated_at"])
                FinancialLedgerEntry.objects.create(
                    transaction=item, account=account, direction=item.direction,
                    amount=item.amount, balance_before=before, balance_after=after,
                    actor=request.user,
                )
                item.status = FinancialTransaction.Status.APPROVED
            else:
                item.status = FinancialTransaction.Status.REJECTED
            item.reviewed_by = manager
            item.review_note = note
            item.reviewed_at = timezone.now()
            item.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])
            _audit(request.user, "financial_transaction.reviewed", "financial_transaction",
                   item.public_id, FinancialTransactionSerializer(item).data)
        from apps.notifications.models import Notification
        Notification.objects.create(
            recipient=item.initiated_by.user, actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="نتیجه بررسی تراکنش مالی",
            body=f"{item.amount} {item.account.currency}: {item.get_status_display()}",
            target_type="financial_transaction", target_id=str(item.public_id),
        )
        return Response(FinancialTransactionSerializer(item).data)


class FinancialLedgerView(generics.ListAPIView):
    serializer_class = FinancialLedgerEntrySerializer
    permission_classes = [IsPlatformManager]

    def get_queryset(self):
        queryset = FinancialLedgerEntry.objects.select_related(
            "account", "transaction"
        ).all()
        account = self.request.query_params.get("account")
        currency = self.request.query_params.get("currency")
        if account:
            queryset = queryset.filter(account__public_id=account)
        if currency:
            queryset = queryset.filter(account__currency=currency.upper())
        return queryset.order_by("-created_at", "-pk")



class FinancialSummaryView(APIView):
    permission_classes = [IsPlatformManager]

    def get(self, request):
        from collections import defaultdict
        from decimal import Decimal
        from django.db.models import Sum
        from django.utils.dateparse import parse_date

        start_raw = request.query_params.get("from")
        end_raw = request.query_params.get("to")
        start = parse_date(start_raw) if start_raw else None
        end = parse_date(end_raw) if end_raw else None
        if start_raw and not start:
            raise ValidationError({"from": "تاریخ شروع باید به قالب YYYY-MM-DD باشد."})
        if end_raw and not end:
            raise ValidationError({"to": "تاریخ پایان باید به قالب YYYY-MM-DD باشد."})
        if start and end and end < start:
            raise ValidationError({"to": "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد."})

        entries = FinancialLedgerEntry.objects.select_related("account", "transaction")
        if start:
            entries = entries.filter(created_at__date__gte=start)
        if end:
            entries = entries.filter(created_at__date__lte=end)
        grouped = entries.values(
            "account__currency", "direction", "transaction__purpose"
        ).annotate(total=Sum("amount")).order_by("account__currency", "direction", "transaction__purpose")

        summary = defaultdict(lambda: {
            "inflows": Decimal("0"), "outflows": Decimal("0"), "by_purpose": {}
        })
        for row in grouped:
            currency = row["account__currency"]
            direction = row["direction"]
            purpose = row["transaction__purpose"]
            amount = row["total"] or Decimal("0")
            key = "inflows" if direction == FinancialTransaction.Direction.IN else "outflows"
            summary[currency][key] += amount
            purpose_totals = summary[currency]["by_purpose"].setdefault(
                purpose, {"inflows": Decimal("0"), "outflows": Decimal("0")}
            )
            purpose_totals[key] += amount

        balances = FinancialAccount.objects.filter(is_active=True).values("currency").annotate(total=Sum("balance"))
        balance_map = {row["currency"]: row["total"] or Decimal("0") for row in balances}
        currencies = sorted(set(summary.keys()) | set(balance_map.keys()))
        results = []
        for currency in currencies:
            item = summary[currency]
            results.append({
                "currency": currency,
                "inflows": str(item["inflows"]),
                "outflows": str(item["outflows"]),
                "net_cash_flow": str(item["inflows"] - item["outflows"]),
                "current_active_account_balances": str(balance_map.get(currency, Decimal("0"))),
                "by_purpose": {purpose: {side: str(value) for side, value in totals.items()}\n                               for purpose, totals in item["by_purpose"].items()},
            })
        return Response({"from": start.isoformat() if start else None,
                         "to": end.isoformat() if end else None,
                         "basis": "approved_financial_ledger_entries",
                         "currencies": results})


class ManagerCommissionBalanceView(APIView):
    permission_classes = [IsPlatformManager]

    def get(self, request):
        from django.db.models import Sum
        from .models import ManagerCommissionAllocation, ManagerCommissionPayoutRequest
        manager = PlatformManagerAccount.objects.get(user=request.user, is_active=True)
        currencies = set(ManagerCommissionAllocation.objects.filter(manager=manager).values_list("currency", flat=True))
        currencies.update(ManagerCommissionPayoutRequest.objects.filter(manager=manager).values_list("currency", flat=True))
        rows = []
        reserved_statuses = [ManagerCommissionPayoutRequest.Status.PENDING, ManagerCommissionPayoutRequest.Status.PROCESSING]
        for currency in sorted(currencies):
            gross_share = ManagerCommissionAllocation.objects.filter(manager=manager, currency=currency).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            from .models import EmployeeSalaryExpenseAllocation
            payroll_share = EmployeeSalaryExpenseAllocation.objects.filter(
                manager=manager, currency=currency
            ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            accrued = max(Decimal("0.00"), gross_share - payroll_share)
            paid = ManagerCommissionPayoutRequest.objects.filter(manager=manager, currency=currency, status=ManagerCommissionPayoutRequest.Status.PAID).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            reserved = ManagerCommissionPayoutRequest.objects.filter(manager=manager, currency=currency, status__in=reserved_statuses).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            rows.append({"currency": currency, "total_accrued": str(accrued), "already_paid": str(paid),
                         "reserved": str(reserved), "available": str(max(Decimal("0.00"), accrued - paid - reserved))})
        return Response({"balances": rows})


class ManagerCommissionPayoutListCreateView(generics.ListCreateAPIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    serializer_class = ManagerCommissionPayoutRequestSerializer
    permission_classes = [IsPlatformManager]

    def get_queryset(self):
        from .models import ManagerCommissionPayoutRequest
        return ManagerCommissionPayoutRequest.objects.filter(
            manager__user=self.request.user
        ).select_related("manager").order_by("-created_at")

    def create(self, request, *args, **kwargs):
        from django.db import transaction
        from django.db.models import Sum
        from .models import ManagerCommissionAllocation, ManagerCommissionPayoutRequest
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            manager = PlatformManagerAccount.objects.select_for_update().get(user=request.user, is_active=True)
            amount = serializer.validated_data["amount"]
            currency = serializer.validated_data["currency"]
            gross_share = ManagerCommissionAllocation.objects.filter(manager=manager, currency=currency).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            from .models import EmployeeSalaryExpenseAllocation
            payroll_share = EmployeeSalaryExpenseAllocation.objects.filter(
                manager=manager, currency=currency
            ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            accrued = max(Decimal("0.00"), gross_share - payroll_share)
            reserved_statuses = [ManagerCommissionPayoutRequest.Status.PENDING, ManagerCommissionPayoutRequest.Status.PROCESSING]
            paid = ManagerCommissionPayoutRequest.objects.filter(manager=manager, currency=currency, status=ManagerCommissionPayoutRequest.Status.PAID).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            reserved = ManagerCommissionPayoutRequest.objects.filter(manager=manager, currency=currency, status__in=reserved_statuses).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
            available = accrued - paid - reserved
            if amount > available:
                raise ValidationError({"amount": f"موجودی قابل برداشت کافی نیست. موجودی قابل برداشت: {available} {currency}"})
            payout = serializer.save(manager=manager)
        _audit(request.user, "manager_commission_payout.requested", "manager_commission_payout",
               payout.public_id, {"amount": str(payout.amount), "currency": payout.currency, "status": payout.status})
        return Response(self.get_serializer(payout).data, status=201)


class ManagerCommissionPayoutCancelView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    permission_classes = [IsPlatformManager]

    def post(self, request, public_id):
        from django.db import transaction
        from .models import ManagerCommissionPayoutRequest
        with transaction.atomic():
            payout = ManagerCommissionPayoutRequest.objects.select_for_update().filter(
                public_id=public_id, manager__user=request.user
            ).first()
            if not payout:
                raise ValidationError("درخواست برداشت پیدا نشد.")
            if payout.status != ManagerCommissionPayoutRequest.Status.PENDING:
                raise ValidationError("فقط درخواستِ در صف پرداخت قابل لغو است.")
            payout.status = ManagerCommissionPayoutRequest.Status.CANCELLED
            payout.save(update_fields=["status", "updated_at"])
        return Response(ManagerCommissionPayoutRequestSerializer(payout).data)


class EmployeeSalaryExpenseListCreateView(generics.ListCreateAPIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    serializer_class = EmployeeSalaryExpenseSerializer
    permission_classes = [IsPlatformManager]

    def get_queryset(self):
        from .models import EmployeeSalaryExpense
        return EmployeeSalaryExpense.objects.select_related("proposed_by", "reviewed_by").order_by("-created_at")

    def perform_create(self, serializer):
        from .models import EmployeeSalaryExpense
        manager = PlatformManagerAccount.objects.get(user=self.request.user, is_active=True)
        expense = serializer.save(proposed_by=manager)
        _audit(self.request.user, "employee_salary_expense.proposed", "employee_salary_expense",
               expense.public_id, {"amount": str(expense.amount), "currency": expense.currency,
               "employee": expense.employee_name, "status": expense.status})


class EmployeeSalaryExpenseReviewView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "manager_sensitive"
    permission_classes = [IsPlatformManager]

    def post(self, request, public_id):
        from django.db import transaction
        from .models import EmployeeSalaryExpense
        from .serializers import EmployeeSalaryExpenseSerializer
        with transaction.atomic():
            expense = EmployeeSalaryExpense.objects.select_for_update().filter(public_id=public_id).first()
            if not expense:
                raise ValidationError("هزینه حقوق پیدا نشد.")
            if expense.status != EmployeeSalaryExpense.Status.PENDING:
                raise ValidationError("این هزینه قبلاً بررسی شده است.")
            reviewer = PlatformManagerAccount.objects.get(user=request.user, is_active=True)
            if reviewer.pk == expense.proposed_by_id:
                raise ValidationError("مدیر ثبت‌کننده نمی‌تواند هزینه حقوق را خودش تأیید کند.")
            action = request.data.get("action")
            if action not in ("approve", "reject"):
                raise ValidationError({"action": "مقدار action باید approve یا reject باشد."})
            if action == "approve":
                from .services import allocate_salary_expense_to_owners
                allocate_salary_expense_to_owners(expense)
                expense.status = EmployeeSalaryExpense.Status.APPROVED
            else:
                expense.status = EmployeeSalaryExpense.Status.REJECTED
            expense.reviewed_by = reviewer
            expense.review_note = str(request.data.get("review_note", "")).strip()[:1000]
            expense.reviewed_at = timezone.now()
            expense.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])
        _audit(request.user, "employee_salary_expense.reviewed", "employee_salary_expense",
               expense.public_id, {"status": expense.status, "review_note": expense.review_note})
        return Response(EmployeeSalaryExpenseSerializer(expense).data)
