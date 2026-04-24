from django.urls import path
from .views import PostListView, PostArticle, news_search, NewsCreateView, PostUpdateView, PostDeleteView, \
    ArticleCreateView, become_author,subscribe_to_category, unsubscribe_from_category,CategoryDetailView,test_logging

urlpatterns = [
    path('',PostListView.as_view(),name='post_list'),
    path('<int:pk>',PostArticle.as_view(),name='post_detail'),
    path('search/',news_search,name='news_search'),

    path('news/create/', NewsCreateView.as_view(), name='news_create'),
    path('news/<int:pk>/edit/', PostUpdateView.as_view(), name='news_edit'),
    path('news/<int:pk>/delete/', PostDeleteView.as_view(), name='news_delete'),
    path('articles/create/', ArticleCreateView.as_view(), name='article_create'),
    path('articles/<int:pk>/edit/', PostUpdateView.as_view(), name='article_edit'),
    path('articles/<int:pk>/delete/', PostDeleteView.as_view(), name='article_delete'),
    path('become-author/', become_author, name = 'become_author'),
    path('subscribe/<int:pk>',subscribe_to_category,name='subscribe'),
    path('unsubscribe/<int:pk>',unsubscribe_from_category,name='unsubscribe'),
    path('category/<int:pk>',CategoryDetailView.as_view(),name='category_detail'),
    path('test-logging/', test_logging, name='test_logging'),

]
