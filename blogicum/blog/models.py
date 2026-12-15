from django.conf import settings
from django.db import models
from django.utils import timezone


class PublishedModel(models.Model):
    is_published = models.BooleanField('Опубликовано', default=True)
    created_at = models.DateTimeField('Добавлено', auto_now_add=True)

    class Meta:
        abstract = True


class Category(PublishedModel):
    title = models.CharField('Заголовок', max_length=256)
    description = models.TextField('Описание')
    slug = models.SlugField('Идентификатор', unique=True)

    def __str__(self):
        return self.title


class Location(PublishedModel):
    name = models.CharField('Название места', max_length=256)

    def __str__(self):
        return self.name


class PostQuerySet(models.QuerySet):
    def published(self):
        return self.filter(
            is_published=True,
            category__is_published=True,
            pub_date__lte=timezone.now(),
        )

    def for_listing(self):
        return self.select_related('author', 'category', 'location').annotate(
            comment_count=models.Count('comments')
        ).order_by('-pub_date', '-pk')


class Post(PublishedModel):
    objects = PostQuerySet.as_manager()

    title = models.CharField('Заголовок', max_length=256)
    text = models.TextField('Текст')
    pub_date = models.DateTimeField('Дата и время публикации',
                                    default=timezone.now)
    author = models.ForeignKey(settings.AUTH_USER_MODEL,
                               on_delete=models.CASCADE,
                               related_name='posts')
    category = models.ForeignKey(Category,
                                 null=True,
                                 on_delete=models.SET_NULL,
                                 related_name='posts',
                                 verbose_name='Категория')
    location = models.ForeignKey(Location,
                                 null=True,
                                 blank=True,
                                 on_delete=models.SET_NULL,
                                 related_name='posts',
                                 verbose_name='Место')
    image = models.ImageField('Изображение', upload_to='posts/', blank=True)

    class Meta:
        ordering = ('-pub_date', '-pk')

    def __str__(self):
        return self.title


class Comment(models.Model):
    post = models.ForeignKey(Post,
                             on_delete=models.CASCADE,
                             related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL,
                               on_delete=models.CASCADE,
                               related_name='comments')
    text = models.TextField('Комментарий')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('created_at', 'pk')
