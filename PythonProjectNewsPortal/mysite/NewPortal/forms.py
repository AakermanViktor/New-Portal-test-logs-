from django import forms
from .models import Post
from allauth.account.forms import SignupForm
from django.contrib.auth.models import Group

from django import forms
from .models import Post, Category


class PostForm(forms.ModelForm):
    categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.all(),
        widget=forms.SelectMultiple(attrs={'size': 10}),  # Выпадающий список
        required=True,
        label='Категории'
    )

    class Meta:
        model = Post
        fields = ['title', 'content', 'categories']

class BasicSignupForm(SignupForm):

    def save(self, request):

        user = super().save(request)

        common_group, created = Group.objects.get_or_create(name='common')
        user.groups.add(common_group)

        return user


class CustomSignupForm(SignupForm):
    first_name = forms.CharField(max_length=30, label='Имя', required=False)
    last_name = forms.CharField(max_length=30, label='Фамилия', required=False)

    def save(self, request):
        user = super().save(request)
        user.first_name = self.cleaned_data.get('first_name', '')
        user.last_name = self.cleaned_data.get('last_name', '')
        user.save()
        return user