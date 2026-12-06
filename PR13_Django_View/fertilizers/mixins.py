class DataMixin:
    title_page = ''
    paginate_by = 4

    def get_title(self):
        return self.title_page

    def get_context_data(self, **kwargs):
        return super().get_context_data(title=self.get_title(), **kwargs)
