import uuid
from django.conf import settings
from django.db import models
from django.utils.text import slugify

class IdeaStatus(models.TextChoices):
    DRAFT = "draft", "پیش‌نویس"
    REVIEW = "review", "در حال بررسی"
    PUBLISHED = "published", "منتشرشده"
    ARCHIVED = "archived", "بایگانی‌شده"

class ProjectStage(models.TextChoices):
    IDEA = "idea", "ایده اولیه"
    RESEARCH = "research", "تحقیق و اعتبارسنجی"
    PROTOTYPE = "prototype", "نمونه اولیه"
    MVP = "mvp", "حداقل محصول پذیرفتنی"
    GROWTH = "growth", "رشد"

class Visibility(models.TextChoices):
    PUBLIC = "public", "عمومی"
    PRIVATE = "private", "خصوصی"

class Idea(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ideas")
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, blank=True)
    summary = models.CharField(max_length=320)
    description = models.TextField()
    problem = models.TextField(blank=True)
    solution = models.TextField(blank=True)
    target_audience = models.TextField(blank=True)
    industry = models.CharField(max_length=100, blank=True, db_index=True)
    tags = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=16, choices=IdeaStatus.choices, default=IdeaStatus.DRAFT, db_index=True)
    visibility = models.CharField(max_length=10, choices=Visibility.choices, default=Visibility.PUBLIC)
    stage = models.CharField(max_length=16, choices=ProjectStage.choices, default=ProjectStage.IDEA)
    seeking_team = models.BooleanField(default=False)
    seeking_investment = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "visibility", "-created_at"])]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)[:200] or str(self.public_id)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

class IdeaBookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="idea_bookmarks")
    idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "idea"], name="unique_idea_bookmark")]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user_id}:{self.idea_id}"


class IdeaComment(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="idea_comments")
    parent = models.ForeignKey("self", on_delete=models.CASCADE, null=True, blank=True, related_name="replies")
    body = models.CharField(max_length=2000)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["idea", "is_deleted", "created_at"], name="idea_comment_list_idx")]


class IdeaLike(models.Model):
    idea = models.ForeignKey(Idea, on_delete=models.CASCADE, related_name="likes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="liked_ideas")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["idea", "user"], name="unique_idea_like_user"),
        ]
