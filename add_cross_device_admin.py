"""
Script to add CrossDeviceQuizState admin to admin.py
"""

admin_code = '''

@admin.register(CrossDeviceQuizState)
class CrossDeviceQuizStateAdmin(admin.ModelAdmin):
    """Admin interface for cross-device quiz state management"""
    list_display = ['student', 'subject', 'folder_name', 'progress_display', 'status_display', 'last_device', 'last_updated']
    list_filter = ['is_active', 'is_completed', 'subject', 'last_updated', 'time_started']
    search_fields = ['student__name', 'student__student_id', 'subject__code', 'folder__name', 'state_key']
    readonly_fields = ['state_key', 'time_started', 'last_updated', 'student', 'subject', 'folder']
    date_hierarchy = 'time_started'
    
    fieldsets = (
        ('Quiz Information', {
            'fields': ('student', 'subject', 'folder', 'state_key')
        }),
        ('Progress', {
            'fields': ('current_question_index', 'current_score', 'correct_count', 'wrong_count')
        }),
        ('Quiz Data', {
            'fields': ('question_bank', 'used_question_ids', 'answers_data'),
            'classes': ('collapse',)
        }),
        ('Timer & Status', {
            'fields': ('time_started', 'time_remaining_seconds', 'last_updated', 'is_completed', 'is_active', 'expires_at')
        }),
        ('Device Tracking', {
            'fields': ('last_device_info', 'last_ip_address')
        }),
    )
    
    def folder_name(self, obj):
        """Display folder name or 'All Questions'"""
        return obj.folder.name if obj.folder else "All Questions"
    folder_name.short_description = 'Folder'
    
    def progress_display(self, obj):
        """Display quiz progress"""
        total = len(obj.question_bank) if obj.question_bank else 0
        current = obj.current_question_index
        percentage = obj.get_progress_percentage()
        return format_html(
            '<span style="font-weight: bold;">{}/{}</span> ({}%)',
            current, total, percentage
        )
    progress_display.short_description = 'Progress'
    
    def status_display(self, obj):
        """Display quiz status with color"""
        if obj.is_completed:
            return format_html('<span style="color: green; font-weight: bold;">✓ Completed</span>')
        elif not obj.is_active:
            return format_html('<span style="color: gray;">Inactive</span>')
        elif obj.is_expired():
            return format_html('<span style="color: red;">Expired</span>')
        else:
            return format_html('<span style="color: blue;">● In Progress</span>')
    status_display.short_description = 'Status'
    
    def last_device(self, obj):
        """Display device info"""
        if not obj.last_device_info:
            return '-'
        
        # Parse user agent to show device type
        ua = obj.last_device_info.lower()
        if 'mobile' in ua or 'android' in ua or 'iphone' in ua:
            icon = '📱'
        elif 'tablet' in ua or 'ipad' in ua:
            icon = '📱'
        else:
            icon = '💻'
        
        ip = obj.last_ip_address or 'Unknown IP'
        return format_html('{} {}', icon, ip)
    last_device.short_description = 'Last Device'
    
    def get_queryset(self, request):
        """Optimize queries"""
        qs = super().get_queryset(request).select_related('student', 'subject', 'folder')
        return qs
    
    def has_add_permission(self, request):
        """Prevent manual creation - states are created automatically"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Allow superusers to modify states if needed"""
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion for cleanup"""
        return request.user.is_superuser
    
    actions = ['mark_as_completed', 'deactivate_states', 'delete_expired_states']
    
    def mark_as_completed(self, request, queryset):
        """Mark selected quiz states as completed"""
        count = queryset.update(is_completed=True, is_active=False)
        self.message_user(request, f'{count} quiz state(s) marked as completed.')
    mark_as_completed.short_description = 'Mark as completed'
    
    def deactivate_states(self, request, queryset):
        """Deactivate selected quiz states"""
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} quiz state(s) deactivated.')
    deactivate_states.short_description = 'Deactivate selected states'
    
    def delete_expired_states(self, request, queryset):
        """Delete expired quiz states"""
        from django.utils import timezone
        expired = queryset.filter(expires_at__lt=timezone.now())
        count = expired.count()
        expired.delete()
        self.message_user(request, f'{count} expired quiz state(s) deleted.')
    delete_expired_states.short_description = 'Delete expired states'
'''

# Read the current admin.py content
with open('attendance/admin.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Append the new admin code
with open('attendance/admin.py', 'a', encoding='utf-8') as f:
    f.write(admin_code)

print("✓ CrossDeviceQuizState admin added successfully!")
