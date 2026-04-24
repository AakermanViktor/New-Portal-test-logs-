from django_filters import FilterSet, CharFilter, DateFilter, ModelChoiceFilter
from .models import Post, Category
from django import forms


class PostFilter(FilterSet):
    # Поиск по названию
    title = CharFilter(
        field_name='title',
        lookup_expr='icontains',
        label='Название содержит',
        widget=forms.TextInput(attrs={'placeholder': 'Введите текст...'})
    )

    # Фильтр по категории
    categories = ModelChoiceFilter(
        field_name='categories',
        queryset=Category.objects.all(),
        label='Категория',
        empty_label='Все категории'
    )

    # Фильтр по дате
    date_posted = DateFilter(
        field_name='date_posted',
        lookup_expr='gte',
        label='Новее даты',
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    class Meta:
        model = Post
        fields = ['title', 'categories', 'date_posted']