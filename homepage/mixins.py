class DataMixin:
    """Общие заголовки, контекст, ошибки форм и параметры пагинации."""

    page_title = "Достижения студентов"
    paginate_by = 6

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        parameters = self.request.GET.copy()
        parameters.pop("page", None)
        context.update(page_title=self.page_title,
                       pagination_query=parameters.urlencode())
        return context

    def paginate_queryset(self, queryset, page_size):
        # Сохраняем поведение предыдущей версии: неверная страница не даёт 404.
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get("page"))
        return paginator, page, page.object_list, page.has_other_pages()

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form), status=400)
