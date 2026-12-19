from rest_framework import serializers

class AIRequestSerializer(serializers.Serializer):
    feature = serializers.ChoiceField(choices=[
        "idea_analysis", "business_plan", "market_research", "technical_guidance"
    ])
    prompt = serializers.CharField(min_length=10, max_length=12000, trim_whitespace=True)
    privacy_level = serializers.ChoiceField(choices=["normal", "sensitive", "confidential"], default="normal")
    allow_external_processing = serializers.BooleanField(default=False)
    max_output_tokens = serializers.IntegerField(min_value=64, max_value=2000, default=800)
