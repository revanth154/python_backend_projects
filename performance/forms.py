from django import forms

from .models import (
    Goal,
    IncrementRecommendation,
    PromotionRecommendation,
)


class GoalAssignForm(forms.ModelForm):
    class Meta:
        model = Goal
        fields = [
            "employee", "performance_cycle", "title", "description",
            "goal_type", "weightage", "target_value",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class SelfAppraisalGoalForm(forms.ModelForm):
    class Meta:
        model = Goal
        fields = ["self_rating", "self_comments", "achieved_value"]
        widgets = {"self_comments": forms.Textarea(attrs={"rows": 2})}


SelfAppraisalFormSet = forms.modelformset_factory(
    Goal, form=SelfAppraisalGoalForm, extra=0
)


class ManagerEvaluationGoalForm(forms.ModelForm):
    class Meta:
        model = Goal
        fields = ["manager_rating", "manager_comments"]
        widgets = {"manager_comments": forms.Textarea(attrs={"rows": 2})}


ManagerEvaluationFormSet = forms.modelformset_factory(
    Goal, form=ManagerEvaluationGoalForm, extra=0
)


class OverallCommentsForm(forms.Form):
    comments = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)


class HRDecisionForm(forms.Form):
    DECISION_CHOICES = [
        ("approve", "Approve"),
        ("send_back", "Send Back for Revision"),
    ]
    decision = forms.ChoiceField(choices=DECISION_CHOICES, widget=forms.RadioSelect)
    comments = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)


class PromotionRecommendationForm(forms.ModelForm):
    class Meta:
        model = PromotionRecommendation
        fields = [
            "current_designation", "recommended_designation",
            "justification", "effective_date",
        ]
        widgets = {
            "justification": forms.Textarea(attrs={"rows": 3}),
            "effective_date": forms.DateInput(attrs={"type": "date"}),
        }


class IncrementRecommendationForm(forms.ModelForm):
    class Meta:
        model = IncrementRecommendation
        fields = ["recommended_percentage", "justification", "effective_date"]
        widgets = {
            "justification": forms.Textarea(attrs={"rows": 3}),
            "effective_date": forms.DateInput(attrs={"type": "date"}),
        }
