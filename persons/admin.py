from django.contrib import admin

from .models import ActivityLog, Person


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = (
        'first_name',
        'second_name',
        'last_names',
        'document_type',
        'document_number',
        'birth_date',
        'gender',
        'email',
        'mobile',
        'updated_at',
    )
    search_fields = (
        'first_name',
        'second_name',
        'last_names',
        'document_number',
        'email',
        'mobile',
    )
    ordering = ('first_name', 'last_names')


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'action', 'details')
    list_filter = ('action',)
    search_fields = ('details',)
