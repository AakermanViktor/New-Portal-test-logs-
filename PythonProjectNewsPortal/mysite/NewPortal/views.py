from django.core.paginator import Paginator
from django.urls import reverse_lazy
from django.shortcuts import render
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from .models import Post,Comment,Category,PostCategory,Author
from .filters import PostFilter
from .forms import PostForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from datetime import date
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator
import logging

# Класс для списка новостей (главная страница)
class PostListView(ListView):
    model = Post
    context_object_name = 'posts'
    ordering = '-date_posted'
    template_name = 'post_list.html'
    paginate_by = 2

    def get_queryset(self):
        queryset = super().get_queryset()
        self.filterset = PostFilter(self.request.GET, queryset=queryset)
        return self.filterset.qs
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filterset'] = self.filterset
        return context



# Класс для детальной страницы одной новости
class PostArticle(DetailView):
    model = Post
    context_object_name = 'post'
    template_name = 'post_detail.html'

def news_search(request):
    posts = Post.objects.all()
    filterset = PostFilter(request.GET, queryset=posts)
    filtered_posts = filterset.qs

    paginator = Paginator(filtered_posts, 2)
    page_number = request.GET.get('page',1)
    page_obj = paginator.get_page(page_number)

    return render(request,'news_search.html',{
        'posts':page_obj,
        'filterset':filterset,
        'page_obj':page_obj,
    })


class BasePostCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'post_edit.html'
    permission_required = 'NewPortal.add_post'
    raise_exception = False

    def dispatch(self, request, *args, **kwargs):
        if not check_daily_limit(request.user):
            messages.error(
                request,
                'Вы превысили лимит публикаций! Можно создавать не более 3 новостей в сутки.'
            )
            return redirect('/news/')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        post = form.save(commit=False)
        post.author = Author.objects.get(user=self.request.user)
        post.save()
        form.save_m2m()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('post_detail', kwargs={'pk': self.object.pk})


class NewsCreateView(BasePostCreateView):
    def form_valid(self, form):
        post = form.save(commit=False)
        post.post_type = 'news'
        response = super().form_valid(form)
        send_notification_to_subscribers(self.object)
        messages.success(self.request, 'Новость успешно создана! Уведомления отправлены подписчикам.')
        return response


class ArticleCreateView(BasePostCreateView):
    def form_valid(self, form):
        post = form.save(commit=False)
        post.post_type = 'article'
        response = super().form_valid(form)
        send_notification_to_subscribers(self.object)
        messages.success(self.request, 'Статья успешно создана!')
        return response


class PostUpdateView(UpdateView,LoginRequiredMixin):
    model = Post
    form_class = PostForm
    template_name = 'post_edit.html'
    permission_required = 'NewPortal.change_post'
    raise_exception = False

    def handle_no_permission(self):
        messages.error(self.request, 'У вас нет прав на редактирование публикаций')
        return redirect('/news/')

    def get_success_url(self):
        return reverse_lazy('post_detail', kwargs={'pk': self.object.pk})



class PostDeleteView(DeleteView):
    model = Post
    template_name = 'post_confirm_delete.html'
    success_url = reverse_lazy('news_list')  # после удаления вернуться к списку
    permission_required = 'NewPortal.delete_post'  # Право на удаление поста
    raise_exception = False

    def handle_no_permission(self):
        messages.error(self.request, 'У вас нет прав на удаление публикаций.')
        return redirect('/news/')


@login_required
def become_author(request):
    user = request.user


    if user.groups.filter(name='authors').exists():
        messages.warning(request, 'Вы уже являетесь автором!')
    else:
        authors_group, created = Group.objects.get_or_create(name='authors')
        user.groups.add(authors_group)
        messages.success(request, 'Поздравляем! Теперь вы автор и можете создавать новости и статьи.')

    return redirect(request.META.get('HTTP_REFERER', '/news/'))


@login_required
def subscribe_to_category(request,pk):
    category = get_object_or_404(Category, id=pk)
    user = request.user
    if user in category.subscribers.all():
        messages.warning(request,f'Вы уже подписаны на категорию "{category.name_category}"')
    else:
        category.subscribers.add(user)
        messages.success(request,f'Вы подписались на категорию "{category.name_category}"!')
    return redirect(request.META.get('HTTP_REFERER', '/news/'))


@login_required
def unsubscribe_from_category(request,pk):
    category = get_object_or_404(Category, id=pk)
    user = request.user
    if user in category.subscribers.all():
        category.subscribers.remove(user)
        messages.success(request,f'Вы отписались от категории "{category.name_category}"!')
    else:
        messages.warning(request,f'Вы не были подписаны на категорию "{category.name_category}"!')
    return redirect(request.META.get('HTTP_REFERER', '/news/'))


def send_notification_to_subscribers(post):
    """Отправляет уведомление подписчикам всех категорий новости"""

    # Получаем все категории этой новости
    categories = post.categories.all()

    # Собираем уникальных подписчиков из всех категорий
    subscribers = set()
    for category in categories:
        for subscriber in category.subscribers.all():
            subscribers.add(subscriber)

    if not subscribers:
        print(f"Нет подписчиков для новости '{post.title}'")
        return

    # Тема письма
    subject = f'Новая публикация: {post.title}'

    html_message = render_to_string('email/notification.html', {
        'post': post,
        'categories': categories,
    })

    plain_message = strip_tags(html_message)

    # Отправляем письма всем подписчикам
    for subscriber in subscribers:
        try:
            # Персонализируем письмо для каждого подписчика
            personalized_html = html_message.replace('{{ username }}', subscriber.username)
            personalized_plain = plain_message.replace('{{ username }}', subscriber.username)

            send_mail(
                subject=subject,
                message=personalized_plain,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[subscriber.email],
                html_message=personalized_html,
                fail_silently=False,
            )
            print(f"Письмо отправлено {subscriber.email}")
        except Exception as e:
            print(f"Ошибка отправки письма {subscriber.email}: {e}")


class CategoryDetailView(DetailView):
    model = Category
    template_name = 'category_detail.html'
    context_object_name = 'category'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.object
        context['posts'] = category.posts.all().order_by('-date_posted')
        if self.request.user.is_authenticated:
            context['is_subscribed'] = self.request.user in self.object.subscribers.all()
        else:
            context['is_subscribed'] = False
        return context


def check_daily_limit(user):
    #Проверяет, не превысил ли пользователь лимит в 3 публикации в сутки
    today = date.today()
    daily_posts_count = Post.objects.filter(
        author__user=user,
        date_posted__date=today
    ).count()

    return daily_posts_count < 3  # True если можно публиковать, False если лимит превышен


logger = logging.getLogger('django')


def test_logging(request):
    logger.debug("Это DEBUG сообщение")
    logger.info("Это INFO сообщение")
    logger.warning("Это WARNING сообщение")
    logger.error("Это ERROR сообщение")
    logger.critical("Это CRITICAL сообщение")

    # Вызов ошибки для проверки стэка
    try:
        1 / 0
    except ZeroDivisionError:
        logger.error("Ошибка деления на ноль", exc_info=True)

    return HttpResponse("Логи отправлены, проверьте консоль!")