from django.contrib import admin

from .models import Question, StudyMaterial

# Register your models here.
admin.site.register(Question)
admin.site.register(StudyMaterial)