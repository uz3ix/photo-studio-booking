class DataMixin:
    """Общие заголовки, контекст и размер страницы для CBV."""

    title_page = None
    paginate_by = 5

    def get_mixin_context(self, context, **kwargs):
        if self.title_page:
            context.setdefault("title", self.title_page)
        context.update(kwargs)
        return context

    def get_context_data(self, **kwargs):
        return self.get_mixin_context(super().get_context_data(**kwargs))
