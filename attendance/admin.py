from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib import messages
from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils.html import format_html, format_html_join
from django.urls import reverse, path
from django.template.response import TemplateResponse
from django.http import HttpResponseForbidden
from .models import Student, Subject, Attendance, Absent, SystemSettings, StudentSubject, EmailLog, SubjectSchedule, Adviser, Course, Instructor, Section, CalendarEvent, AbsenceEvidence, FeatureSuggestion, Question, GameSession, QuestionFolder, QuizAttempt, ExamSchedule, QuizViolation, UserActiveSession, CrossDeviceQuizState, StudentQuestionOrder, BirthdayMessage

@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'is_active', 'student_count', 'created_at']
    search_fields = ['code', 'name', 'description']
    list_filter = ['is_active', 'created_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'description', 'is_active')
        }),
    )
    
    def student_count(self, obj):
        """Display the number of students in this section"""
        return obj.students.count()
    student_count.short_description = 'Students'

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'is_active', 'student_count', 'adviser_count', 'created_at']
    search_fields = ['code', 'name', 'description']
    list_filter = ['is_active', 'created_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'description', 'is_active')
        }),
    )
    
    def student_count(self, obj):
        """Display the number of students in this course"""
        return obj.students.count()
    student_count.short_description = 'Students'
    
    def adviser_count(self, obj):
        """Display the number of advisers for this course"""
        return obj.advisers.count()
    adviser_count.short_description = 'Advisers'

class AdviserAdminForm(forms.ModelForm):
    """Custom form for Adviser admin with password fields"""
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        required=False,
        help_text='Enter password to create a new user account or update existing account password. Leave blank to keep current password.'
    )
    password2 = forms.CharField(
        label='Password confirmation',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        required=False,
        help_text='Enter the same password as above, for verification.'
    )
    
    class Meta:
        model = Adviser
        fields = '__all__'
        exclude = ['user']
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        # Only validate passwords if at least one is provided
        if password1 or password2:
            if password1 != password2:
                raise ValidationError("The two password fields didn't match.")
            if len(password1) < 8:
                raise ValidationError("Password must be at least 8 characters long.")
        
        return cleaned_data

@admin.register(Adviser)
class AdviserAdmin(admin.ModelAdmin):
    form = AdviserAdminForm
    list_display = ['name', 'email', 'employee_id', 'department', 'course_count', 'calendar_event_count', 'has_user_account']
    search_fields = ['name', 'email', 'employee_id', 'department']
    list_filter = ['department', 'courses']
    filter_horizontal = ['courses']
    actions = ['create_user_accounts', 'set_password']
    readonly_fields = ['calendar_events_preview']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'email', 'employee_id', 'department', 'profile_picture', 'courses')
        }),
        ('Calendar', {
            'fields': ('calendar_events_preview',),
            'description': 'Calendar events for this adviser (includes events for their subjects and global events).'
        }),
        ('Login Account', {
            'fields': ('password1', 'password2'),
            'description': 'Set a password to create a user account for this adviser to access the dashboard. If the adviser already has an account, entering a new password will update it. Leave blank to keep the current password or skip account creation.'
        }),
    )
    
    def course_count(self, obj):
        """Display the number of courses assigned to this adviser"""
        return obj.courses.count()
    course_count.short_description = 'Courses'
    
    def calendar_event_count(self, obj):
        """Count calendar events related to this adviser (their subjects + global events)"""
        return CalendarEvent.objects.filter(
            Q(subject__adviser=obj) | Q(subject__instructor__adviser=obj) | Q(subject__isnull=True)
        ).distinct().count()
    calendar_event_count.short_description = 'Calendar Events'

    def calendar_events_preview(self, obj):
        """Render a compact HTML list of recent calendar events relevant to this adviser"""
        events = CalendarEvent.objects.filter(
            Q(subject__adviser=obj) | Q(subject__instructor__adviser=obj) | Q(subject__isnull=True)
        ).select_related('subject', 'created_by').order_by('-date')[:20]
        if not events:
            return "No calendar events"

        rows = format_html_join('\n', '<li><a href="{}">{}</a> — {} {} ({})</li>', (
            (
                reverse('admin:attendance_calendarevent_change', args=(ev.pk,)),
                ev.title,
                ev.date,
                f"[{ev.subject.code}]" if ev.subject else "[Global]",
                ev.event_type,
            ) for ev in events
        ))

        return format_html('<div style="max-height:300px; overflow:auto;"><ul style="margin:0; padding-left: 16px;">{}</ul></div>', rows)
    calendar_events_preview.short_description = 'Calendar Events (recent)'

    def has_user_account(self, obj):
        return obj.user is not None
    has_user_account.boolean = True
    has_user_account.short_description = 'Has Login Account'
    
    def create_user_accounts(self, request, queryset):
        """Create user accounts for selected advisers"""
        created = 0
        skipped = 0
        errors = []
        
        for adviser in queryset:
            if adviser.user:
                skipped += 1
                continue
            
            try:
                # Generate username from employee_id or email prefix
                username = adviser.employee_id or adviser.email.split('@')[0]
                if not username:
                    errors.append(f"{adviser.name}: No employee ID or email")
                    continue
                
                # Check if username already exists
                if User.objects.filter(username=username).exists():
                    # Try with email prefix and name
                    username = f"{adviser.email.split('@')[0]}_{adviser.name.split()[0]}".lower()
                    if User.objects.filter(username=username).exists():
                        errors.append(f"{adviser.name}: Username already exists")
                        continue
                
                # Create user with default password (adviser should change it)
                user = User.objects.create_user(
                    username=username,
                    email=adviser.email,
                    password='adviser123',  # Default password - should be changed
                    first_name=adviser.name.split()[0] if adviser.name.split() else '',
                    last_name=' '.join(adviser.name.split()[1:]) if len(adviser.name.split()) > 1 else '',
                )
                
                # Link adviser to user
                adviser.user = user
                adviser.save()
                created += 1
            except Exception as e:
                errors.append(f"{adviser.name}: {str(e)}")
        
        message = f"Created {created} user account(s)."
        if skipped > 0:
            message += f" Skipped {skipped} (already have accounts)."
        if errors:
            message += f" Errors: {len(errors)}"
            for error in errors[:5]:  # Show first 5 errors
                messages.warning(request, error)
        
        messages.success(request, message)
    
    create_user_accounts.short_description = "Create login accounts for selected advisers"
    
    def set_password(self, request, queryset):
        """Reset password to default for selected advisers"""
        updated = 0
        skipped = 0
        errors = []
        default_password = 'adviser123'
        
        for adviser in queryset:
            if not adviser.user:
                skipped += 1
                errors.append(f"{adviser.name}: No user account. Create account first.")
                continue
            
            try:
                adviser.user.set_password(default_password)
                adviser.user.save()
                updated += 1
            except Exception as e:
                errors.append(f"{adviser.name}: {str(e)}")
        
        message = f"Reset password to default ('{default_password}') for {updated} adviser(s)."
        if skipped > 0:
            message += f" Skipped {skipped} (no user account)."
        if errors:
            for error in errors[:5]:
                messages.warning(request, error)
        
        messages.success(request, message)
        messages.info(request, "Note: To set a custom password, edit the User account directly in the Users admin section.")
    
    set_password.short_description = "Reset password to default for selected advisers"
    
    def save_model(self, request, obj, form, change):
        """Save the adviser and create user account if password is provided"""
        # Handle password and user account creation before saving
        password = form.cleaned_data.get('password1')
        
        # Save the adviser first
        super().save_model(request, obj, form, change)
        
        if password:
            try:
                if obj.user:
                    # Update existing user password
                    obj.user.set_password(password)
                    obj.user.save()
                    messages.success(request, f"Password updated for {obj.name}'s user account.")
                else:
                    # Generate username from employee_id or email prefix
                    username = obj.employee_id or obj.email.split('@')[0]
                    if not username:
                        messages.warning(request, f"Could not create user account for {obj.name}: No employee ID or email prefix available.")
                        return
                    
                    # Check if username already exists (excluding current user if any)
                    existing_user = User.objects.filter(username=username).first()
                    if existing_user and existing_user != obj.user:
                        # Try with email prefix and name
                        username = f"{obj.email.split('@')[0]}_{obj.name.split()[0]}".lower()
                        existing_user = User.objects.filter(username=username).first()
                        if existing_user and existing_user != obj.user:
                            messages.warning(request, f"Could not create user account for {obj.name}: Username already exists. Please create the account manually.")
                            return
                    
                    # Create new user account
                    user = User.objects.create_user(
                        username=username,
                        email=obj.email,
                        password=password,
                        first_name=obj.name.split()[0] if obj.name.split() else '',
                        last_name=' '.join(obj.name.split()[1:]) if len(obj.name.split()) > 1 else '',
                    )
                    obj.user = user
                    obj.save()
                    messages.success(request, f"User account created for {obj.name} with username: {username}")
            except Exception as e:
                messages.error(request, f"Error creating/updating user account for {obj.name}: {str(e)}")

@admin.register(Instructor)
class InstructorAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'employee_id', 'adviser', 'is_active', 'subject_count', 'created_at']
    search_fields = ['name', 'email', 'employee_id', 'adviser__name']
    list_filter = ['is_active', 'adviser', 'created_at']
    autocomplete_fields = ['adviser']
    
    def subject_count(self, obj):
        """Display the number of subjects assigned to this instructor"""
        return obj.subjects.count()
    subject_count.short_description = 'Subjects'

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['rfid_id', 'student_id', 'name', 'course', 'section', 'year', 'is_regular', 'email', 'adviser', 'has_user_account']
    search_fields = ['rfid_id', 'student_id', 'name', 'course__code', 'course__name', 'section__code', 'section__name', 'email', 'adviser__name', 'adviser__email']
    list_filter = ['course', 'section', 'year', 'is_regular', 'adviser']
    autocomplete_fields = ['adviser', 'course', 'section']
    exclude = ['user']
    actions = ['create_user_accounts']
    
    def has_user_account(self, obj):
        return obj.user is not None
    has_user_account.boolean = True
    has_user_account.short_description = 'Has Login Account'
    
    def create_user_accounts(self, request, queryset):
        """Create user accounts for selected students"""
        created = 0
        skipped = 0
        errors = []
        
        for student in queryset:
            if student.user:
                skipped += 1
                continue
            
            try:
                # Generate username from student_id or rfid_id
                username = student.student_id or student.rfid_id
                if not username:
                    errors.append(f"{student.name}: No student ID or RFID ID")
                    continue
                
                # Check if username already exists
                if User.objects.filter(username=username).exists():
                    # Try with email prefix
                    username = student.email.split('@')[0]
                    if User.objects.filter(username=username).exists():
                        errors.append(f"{student.name}: Username already exists")
                        continue
                
                # Create user with default password (student should change it)
                user = User.objects.create_user(
                    username=username,
                    email=student.email,
                    password='student123',  # Default password - should be changed
                    first_name=student.name.split()[0] if student.name.split() else '',
                    last_name=' '.join(student.name.split()[1:]) if len(student.name.split()) > 1 else '',
                )
                
                # Link student to user
                student.user = user
                student.save()
                created += 1
            except Exception as e:
                errors.append(f"{student.name}: {str(e)}")
        
        message = f"Created {created} user account(s)."
        if skipped > 0:
            message += f" Skipped {skipped} (already have accounts)."
        if errors:
            message += f" Errors: {len(errors)}"
            for error in errors[:5]:  # Show first 5 errors
                messages.warning(request, error)
        
        messages.success(request, message)
    
    create_user_accounts.short_description = "Create login accounts for selected students"

@admin.register(FeatureSuggestion)
class FeatureSuggestionAdmin(admin.ModelAdmin):
    list_display = ['title', 'student', 'status', 'created_at']
    search_fields = ['title', 'description', 'student__name', 'student__email']
    list_filter = ['status', 'created_at']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']

class SubjectScheduleInline(admin.TabularInline):
    model = SubjectSchedule
    extra = 1
    fields = ['day_of_week', 'time_start', 'time_end']
    verbose_name = "Schedule Entry"
    verbose_name_plural = "Schedule Entries"
    
    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        # Customize the form to show day names in a more readable way
        return formset

class SubjectAdminForm(forms.ModelForm):
    """Custom form to handle adviser auto-assignment from instructor"""
    class Meta:
        model = Subject
        fields = '__all__'
        widgets = {
            'adviser': forms.HiddenInput(),  # Hide adviser field, it's auto-set
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hide adviser field completely
        if 'adviser' in self.fields:
            self.fields['adviser'].widget = forms.HiddenInput()
            self.fields['adviser'].required = False
    
    def clean(self):
        cleaned_data = super().clean()
        code = cleaned_data.get('code')
        instructor = cleaned_data.get('instructor')
        
        # Determine the adviser that will be used (same logic as in save_model)
        adviser = None
        if instructor:
            # Access adviser from instructor - ensure it's loaded
            if hasattr(instructor, 'adviser') and instructor.adviser:
                adviser = instructor.adviser
            elif instructor.pk:
                # If adviser not loaded, fetch it
                try:
                    instructor_obj = Instructor.objects.select_related('adviser').get(pk=instructor.pk)
                    if instructor_obj.adviser:
                        adviser = instructor_obj.adviser
                except Instructor.DoesNotExist:
                    pass
        
        # If no adviser from instructor, check if instance has one (for editing)
        if not adviser and self.instance and self.instance.pk:
            if self.instance.adviser:
                adviser = self.instance.adviser
        
        # Validate unique constraint if we have both code and adviser
        if code and adviser:
            # Check if another subject with same code and adviser exists
            existing_subjects = Subject.objects.filter(code=code, adviser=adviser)
            # Exclude current instance if editing
            if self.instance and self.instance.pk:
                existing_subjects = existing_subjects.exclude(pk=self.instance.pk)
            
            if existing_subjects.exists():
                existing_subject = existing_subjects.first()
                raise ValidationError(
                    f"A subject with code '{code}' already exists for adviser '{adviser.name}'. "
                    f"Existing subject: {existing_subject.name} (ID: {existing_subject.pk}). "
                    "Please choose a different code or assign a different instructor/adviser."
                )
        
        return cleaned_data

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    form = SubjectAdminForm
    list_display = ['code', 'name', 'semester', 'get_instructor_display', 'get_adviser_display', 'course', 'is_active', 'schedule_count']
    search_fields = ['code', 'name', 'instructor__name', 'instructor__adviser__name', 'instructor__adviser__email', 'course__code', 'course__name']
    list_filter = ['is_active', 'semester', 'instructor', 'course', 'instructor__adviser']
    autocomplete_fields = ['course', 'instructor']
    inlines = [SubjectScheduleInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'semester', 'instructor', 'course', 'is_active'),
            'description': 'The adviser is automatically determined from the instructor. Select an instructor to assign the subject to their adviser.'
        }),
        ('General Schedule (Fallback)', {
            'fields': ('schedule_days', 'schedule_time_start', 'schedule_time_end'),
            'description': 'These fields are used as fallback when no specific schedule entries exist. Use Schedule Entries below for proper date identification.'
        }),
    )
    
    def get_queryset(self, request):
        """Filter subjects so advisers only see their own subjects (based on instructor)"""
        qs = super().get_queryset(request).select_related('instructor', 'instructor__adviser', 'adviser')
        if request.user.is_superuser:
            return qs
        # Check if user is an adviser
        if hasattr(request.user, 'adviser_profile'):
            # Filter by instructor's adviser OR direct adviser field (for backward compatibility)
            return qs.filter(
                Q(instructor__adviser=request.user.adviser_profile) | 
                Q(adviser=request.user.adviser_profile)
            )
        # For staff users without adviser profile, show all
        if request.user.is_staff:
            return qs
        return qs.none()
    
    def get_readonly_fields(self, request, obj=None):
        """No readonly fields needed since adviser is auto-set from instructor"""
        return []
    
    def get_fieldsets(self, request, obj=None):
        """Return fieldsets without adviser field"""
        return self.fieldsets
    
    def save_model(self, request, obj, form, change):
        """Automatically set adviser from instructor's adviser"""
        # Set adviser from instructor if instructor is assigned
        if obj.instructor:
            # Ensure we have the latest instructor with adviser relationship loaded
            if obj.instructor.pk:
                try:
                    instructor_obj = Instructor.objects.select_related('adviser').get(pk=obj.instructor.pk)
                    if instructor_obj.adviser:
                        obj.adviser = instructor_obj.adviser
                except Instructor.DoesNotExist:
                    pass
            elif hasattr(obj.instructor, 'adviser') and obj.instructor.adviser:
                obj.adviser = obj.instructor.adviser
        
        # Fallback: if no instructor but user is an adviser, set from user's adviser profile
        if not obj.adviser and hasattr(request.user, 'adviser_profile'):
            obj.adviser = request.user.adviser_profile
        
        # Final validation check before saving (as a safety net, form validation should catch most cases)
        if obj.code and obj.adviser:
            existing_subjects = Subject.objects.filter(code=obj.code, adviser=obj.adviser)
            # Exclude current instance if editing
            if change and obj.pk:
                existing_subjects = existing_subjects.exclude(pk=obj.pk)
            
            if existing_subjects.exists():
                existing_subject = existing_subjects.first()
                from django.contrib import messages
                messages.error(
                    request,
                    f"Cannot save: A subject with code '{obj.code}' already exists for adviser '{obj.adviser.name}'. "
                    f"Existing subject: {existing_subject.name} (ID: {existing_subject.pk}). "
                    "Please choose a different code or assign a different instructor/adviser."
                )
                raise ValidationError(
                    f"A subject with code '{obj.code}' already exists for adviser '{obj.adviser.name}'."
                )
        
        super().save_model(request, obj, form, change)
    
    def get_instructor_display(self, obj):
        """Display the instructor name clearly"""
        if obj.instructor:
            return obj.instructor.name
        return "—"
    get_instructor_display.short_description = "Instructor"
    get_instructor_display.admin_order_field = 'instructor__name'
    
    def get_adviser_display(self, obj):
        """Display the adviser name from instructor or direct adviser field"""
        # Prefer adviser from instructor
        if obj.instructor and obj.instructor.adviser:
            return obj.instructor.adviser.name
        # Fallback to direct adviser field
        if obj.adviser:
            return obj.adviser.name
        return "—"
    get_adviser_display.short_description = "Adviser"
    get_adviser_display.admin_order_field = 'instructor__adviser__name'
    
    def schedule_count(self, obj):
        """Display the number of schedule entries"""
        count = obj.schedules.count()
        return f"{count} schedule(s)"
    schedule_count.short_description = "Schedules"

class AbsenceEvidenceInline(admin.TabularInline):
    model = AbsenceEvidence
    extra = 0
    readonly_fields = ['file_preview']

    def file_preview(self, obj):
        if obj.file:
            return format_html('<a href="{0}" target="_blank"><img src="{0}" style="max-height: 100px; max-width: 150px;" /></a>', obj.file.url)
        return "No file"
    file_preview.short_description = "Preview"

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'get_adviser_display', 'date', 'time', 'status']
    list_filter = ['status', 'date', 'subject', 'subject__adviser']
    search_fields = ['student__name', 'student__rfid_id', 'subject__code', 'subject__adviser__name']
    date_hierarchy = 'date'
    inlines = [AbsenceEvidenceInline]
    
    def get_queryset(self, request):
        """Filter attendance records so advisers only see their own attendance records"""
        qs = super().get_queryset(request).select_related('student', 'subject', 'subject__adviser', 'subject__instructor', 'subject__instructor__adviser')
        if request.user.is_superuser or request.user.is_staff:
            return qs
        # Check if user is an adviser
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            # Get subjects where:
            # 1. Subject's adviser matches this adviser, OR
            # 2. Subject's instructor belongs to this adviser
            adviser_subject_ids = Subject.objects.filter(
                Q(adviser=adviser) | Q(instructor__adviser=adviser)
            ).values_list('id', flat=True)
            # Also get subjects where adviser's assigned students are enrolled AND subject's instructor belongs to this adviser
            adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
            enrolled_subject_ids = StudentSubject.objects.filter(
                student_id__in=adviser_student_ids
            ).values_list('subject_id', flat=True).distinct()
            # Filter enrolled subjects to only those where instructor belongs to this adviser or subject's adviser matches
            valid_enrolled_subject_ids = Subject.objects.filter(
                id__in=enrolled_subject_ids
            ).filter(
                Q(instructor__adviser=adviser) | Q(adviser=adviser)
            ).values_list('id', flat=True)
            # Combine both: attendance for subjects created by adviser OR subjects their students are enrolled in with valid instructor
            all_subject_ids = list(adviser_subject_ids) + list(valid_enrolled_subject_ids)
            return qs.filter(subject_id__in=all_subject_ids).distinct()
        # For other users, show no attendance records
        return qs.none()
    
    def get_adviser_display(self, obj):
        """Display the adviser name for the subject"""
        if obj.subject and obj.subject.adviser:
            return obj.subject.adviser.name
        return "—"
    get_adviser_display.short_description = "Adviser"
    get_adviser_display.admin_order_field = 'subject__adviser__name'


@admin.register(Absent)
class AbsentAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'get_adviser_display', 'date', 'time_in', 'time_out', 'notes', 'evidence_preview']
    list_filter = ['date', 'subject', 'subject__adviser']
    search_fields = ['student__name', 'student__rfid_id', 'subject__code', 'subject__adviser__name']
    date_hierarchy = 'date'
    inlines = [AbsenceEvidenceInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request).select_related('student', 'subject', 'subject__adviser').prefetch_related('evidences')
        return qs.filter(status='ABSENT')

    def evidence_preview(self, obj):
        evidences = obj.evidences.all()
        if not evidences:
            return "-"
        
        html_parts = []
        for evidence in evidences:
            if evidence.file:
                url = evidence.file.url
                if url.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                    html_parts.append(f'<a href="{url}" target="_blank"><img src="{url}" style="height: 30px; margin-right: 5px; border: 1px solid #ccc;" /></a>')
                else:
                    html_parts.append(f'<a href="{url}" target="_blank" style="margin-right: 5px;">[File]</a>')
        return format_html("".join(html_parts))
    
    evidence_preview.short_description = "Evidence"

    def get_adviser_display(self, obj):
        if obj.subject and obj.subject.adviser:
            return obj.subject.adviser.name
        return "—"
    get_adviser_display.short_description = "Adviser"
    get_adviser_display.admin_order_field = 'subject__adviser__name'

@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Semester Settings', {
            'fields': ('semester_start_date', 'semester_end_date')
        }),
        ('Class Time Settings', {
            'fields': ('class_start_time', 'class_end_time')
        }),
        ('Attendance Settings', {
            'fields': ('grace_period_minutes', 'late_threshold_minutes', 'absent_threshold_percent')
        }),
        ('Time Validation Settings', {
            'fields': ('enable_time_validation', 'early_attendance_minutes', 'late_attendance_minutes', 'timeout_before_minutes')
        }),
        ('Display Settings', {
            'fields': ('enable_timeout_display',),
            'description': 'Control the display of various features in the system'
        }),
        ('Admin Panel Settings', {
            'fields': ('questions_per_page',),
            'description': 'Configure admin panel display options (Range: 10-500 questions per page)'
        }),
        ('Quiz/Question Settings', {
            'fields': ('default_question_points',),
            'description': 'Default points assigned to new questions (Range: 1-100 points)'
        }),
        ('Notification Settings', {
            'fields': ('email_notifications_enabled', 'auto_send_reports', 'send_warnings_after')
        }),
        ('System Settings', {
            'fields': ('auto_backup_enabled', 'data_retention_years', 'last_sync')
        }),
    )
    readonly_fields = ['last_sync']
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(StudentSubject)
class StudentSubjectAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'academic_year', 'semester']
    list_filter = ['academic_year', 'semester', 'subject']
    search_fields = ['student__name', 'subject__code']

@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ['student', 'email_to', 'email_type', 'status', 'sent_at', 'created_at']
    list_filter = ['status', 'email_type', 'created_at']
    search_fields = ['student__name', 'email_to', 'subject']
    readonly_fields = ['created_at', 'sent_at']

@admin.register(SubjectSchedule)
class SubjectScheduleAdmin(admin.ModelAdmin):
    list_display = ['subject', 'get_day_name', 'time_start', 'time_end', 'created_at']
    list_filter = ['subject', 'day_of_week']
    search_fields = ['subject__code', 'subject__name']
    fields = ['subject', 'day_of_week', 'time_start', 'time_end']
    
    def get_day_name(self, obj):
        """Display day name instead of number"""
        if obj.day_of_week is not None:
            return dict(SubjectSchedule.DAY_CHOICES).get(obj.day_of_week, 'Unknown')
        return 'N/A'
    get_day_name.short_description = 'Day'


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ['title', 'date', 'event_type', 'subject', 'created_by', 'created_at']
    search_fields = ['title', 'description', 'subject__code', 'subject__name', 'created_by__username']
    list_filter = ['event_type', 'date', 'subject']
    date_hierarchy = 'date'
    readonly_fields = ['created_at', 'created_by']
    autocomplete_fields = ['subject', 'created_by']

    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def get_urls(self):
        """Add a custom admin URL to display the full calendar template inside admin."""
        urls = super().get_urls()
        custom_urls = [
            path('calendar/', self.admin_site.admin_view(self.calendar_view), name='attendance_calendarevent_calendar'),
        ]
        return custom_urls + urls

    def calendar_view(self, request):
        """Render the existing calendar events template within the admin site for staff users."""
        if not request.user.is_staff:
            return HttpResponseForbidden('Forbidden')

        adviser_id = request.GET.get('adviser_id')
        qs = CalendarEvent.objects.select_related('subject', 'created_by')

        if adviser_id:
            try:
                adviser_obj = Adviser.objects.get(pk=adviser_id)
                if adviser_obj.user:
                    events = qs.filter(created_by=adviser_obj.user)
                else:
                    events = qs.none()
            except Adviser.DoesNotExist:
                messages.warning(request, 'Adviser not found; showing all events.')
                events = qs.all()
        else:
            events = qs.all()

        advisers = Adviser.objects.order_by('name').all()
        events = events.order_by('-date', 'start_time', 'id')

        context = dict(
            self.admin_site.each_context(request),
            events=events,
            advisers=advisers,
            selected_adviser_id=int(adviser_id) if adviser_id and adviser_id.isdigit() else None,
            in_admin=True,
        )
        return TemplateResponse(request, 'attendance/calendar_events.html', context)

@admin.register(QuestionFolder)
class QuestionFolderAdmin(admin.ModelAdmin):
    list_display = ['name', 'subject', 'question_count_display', 'timer_status', 'is_active', 'created_by', 'created_at']
    list_filter = ['subject', 'is_active', 'timer_enabled', 'created_at']
    search_fields = ['name', 'description', 'subject__code', 'subject__name']
    autocomplete_fields = ['subject', 'created_by']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Folder Information', {
            'fields': ('name', 'subject', 'description', 'is_active')
        }),
        ('Quiz Settings', {
            'fields': ('timer_enabled', 'time_limit_minutes', 'max_attempts'),
            'description': 'Configure how students interact with questions in this folder'
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def question_count_display(self, obj):
        """Display the number of questions in this folder"""
        count = obj.questions.count()
        return f"{count} question{'s' if count != 1 else ''}"
    question_count_display.short_description = 'Questions'
    
    def timer_status(self, obj):
        """Display timer status with icon"""
        if obj.timer_enabled:
            return "⏱️ Enabled"
        return "🔕 Disabled"
    timer_status.short_description = 'Timer'
    
    def next_button_status(self, obj):
        """Display next button status with icon"""
        if obj.enable_next_button:
            return "▶️ Enabled"
        return "⏭️ Disabled"
    next_button_status.short_description = 'Next Button'
    
    def get_queryset(self, request):
        """Filter folders so advisers only see folders for their subjects"""
        qs = super().get_queryset(request).select_related('subject', 'created_by')
        if request.user.is_superuser:
            return qs
        # Check if user is an adviser
        if hasattr(request.user, 'adviser_profile'):
            # Filter by subjects registered to this adviser
            return qs.filter(
                Q(subject__instructor__adviser=request.user.adviser_profile) |
                Q(subject__adviser=request.user.adviser_profile)
            ).distinct()
        return qs
    
    def save_model(self, request, obj, form, change):
        """Auto-fill created_by if creating new folder"""
        if not change and not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['question_text_preview', 'subject', 'folder', 'question_type', 'difficulty', 'points', 'correct_answer', 'options_count', 'image_preview', 'is_active', 'created_by', 'created_at']
    list_filter = ['subject', 'folder', 'question_type', 'difficulty', 'is_active', 'created_at', 'subject__semester']
    search_fields = ['question_text', 'subject__code', 'subject__name', 'folder__name', 'option_a', 'option_b', 'option_c', 'option_d', 'explanation']
    autocomplete_fields = ['subject', 'folder', 'created_by']
    actions = ['activate_questions', 'deactivate_questions', 'duplicate_questions', 'set_difficulty_easy', 'set_difficulty_medium', 'set_difficulty_hard']
    date_hierarchy = 'created_at'
    fieldsets = (
        ('Question Information', {
            'fields': ('subject', 'folder', 'question_type', 'difficulty', 'question_text', 'image', 'points', 'is_active'),
            'description': 'Select the subject and type of question. The subject determines which semester and course this question belongs to. Optionally assign to a folder (e.g., Quiz 1, Final Exam). Add an image if needed (diagrams, charts, photos, etc.).'
        }),
        ('Answer Options', {
            'fields': ('option_a', 'option_b', 'option_c', 'option_d', 'correct_answer'),
            'description': 'Fill in at least options A and B. Options C and D are optional. Select the correct answer from the dropdown.'
        }),
        ('Additional Information', {
            'fields': ('explanation', 'created_by'),
            'classes': ('collapse',),
            'description': 'Optional explanation shown after answering. Creator field is auto-filled.'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ['created_at', 'updated_at']
    
    def get_list_per_page(self, request):
        """Get list_per_page from SystemSettings"""
        try:
            settings = SystemSettings.get_settings()
            return settings.questions_per_page
        except:
            return 50
    
    def get_queryset(self, request):
        """Filter questions so advisers only see questions for their subjects"""
        qs = super().get_queryset(request).select_related('subject', 'folder', 'subject__instructor', 'subject__instructor__adviser', 'created_by')
        if request.user.is_superuser:
            return qs
        # Check if user is an adviser
        if hasattr(request.user, 'adviser_profile'):
            # Filter by subjects registered to this adviser
            return qs.filter(
                Q(subject__instructor__adviser=request.user.adviser_profile) |
                Q(subject__adviser=request.user.adviser_profile)
            )
        # For staff users without adviser profile, show all
        if request.user.is_staff:
            return qs
        return qs.none()
    
    def save_model(self, request, obj, form, change):
        """Auto-set created_by if not set"""
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def question_text_preview(self, obj):
        """Show preview of question text"""
        preview = obj.question_text[:80]
        if len(obj.question_text) > 80:
            preview += '...'
        return preview
    question_text_preview.short_description = 'Question'
    question_text_preview.admin_order_field = 'question_text'
    
    def options_count(self, obj):
        """Count how many options are provided"""
        count = 2  # A and B are always present
        if obj.option_c:
            count += 1
        if obj.option_d:
            count += 1
        return f"{count} options"
    options_count.short_description = 'Options'

    def image_preview(self, obj):
        """Display a thumbnail preview of the question image"""
        if obj.image:
            from django.utils.html import format_html
            return format_html('<img src="{}" style="max-height: 50px; max-width: 100px; border-radius: 4px;" />', obj.image.url)
        return "-"
    image_preview.short_description = 'Image'

    # Bulk actions
    def activate_questions(self, request, queryset):
        """Activate selected questions"""
        updated = queryset.update(is_active=True)
        messages.success(request, f"Activated {updated} question(s).")
    activate_questions.short_description = "Activate selected questions"
    
    def deactivate_questions(self, request, queryset):
        """Deactivate selected questions"""
        updated = queryset.update(is_active=False)
        messages.success(request, f"Deactivated {updated} question(s).")
    deactivate_questions.short_description = "Deactivate selected questions"
    
    def duplicate_questions(self, request, queryset):
        """Duplicate selected questions"""
        count = 0
        for question in queryset:
            question.pk = None
            question.id = None
            question.question_text = f"[COPY] {question.question_text}"
            question.created_by = request.user
            question.save()
            count += 1
        messages.success(request, f"Duplicated {count} question(s). You can now edit them.")
    duplicate_questions.short_description = "Duplicate selected questions"
    
    def set_difficulty_easy(self, request, queryset):
        """Set difficulty to Easy"""
        updated = queryset.update(difficulty='easy')
        messages.success(request, f"Set {updated} question(s) to Easy difficulty.")
    set_difficulty_easy.short_description = "Set difficulty to Easy"
    
    def set_difficulty_medium(self, request, queryset):
        """Set difficulty to Medium"""
        updated = queryset.update(difficulty='medium')
        messages.success(request, f"Set {updated} question(s) to Medium difficulty.")
    set_difficulty_medium.short_description = "Set difficulty to Medium"
    
    def set_difficulty_hard(self, request, queryset):
        """Set difficulty to Hard"""
        updated = queryset.update(difficulty='hard')
        messages.success(request, f"Set {updated} question(s) to Hard difficulty.")
    set_difficulty_hard.short_description = "Set difficulty to Hard"


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'question_preview', 'is_correct', 'quiz_points', 'time_taken_seconds', 'answered_at']
    list_filter = ['is_correct', 'subject', 'answered_at', 'student__course', 'student__section']
    search_fields = ['student__name', 'student__rfid_id', 'subject__code', 'subject__name', 'question__question_text']
    autocomplete_fields = ['student', 'subject', 'question']
    readonly_fields = ['student', 'question', 'subject', 'is_correct', 'answered_at', 'game_score', 'quiz_points', 'time_taken_seconds', 'question_details']
    date_hierarchy = 'answered_at'
    list_per_page = 100
    actions = ['export_as_csv', 'export_as_pdf']
    
    fieldsets = (
        ('Session Information', {
            'fields': ('student', 'subject', 'answered_at')
        }),
        ('Question Details', {
            'fields': ('question', 'question_details', 'is_correct')
        }),
        ('Scoring', {
            'fields': ('quiz_points', 'game_score', 'time_taken_seconds')
        }),
    )
    
    def question_preview(self, obj):
        """Show a preview of the question text"""
        return obj.question.question_text[:50] + '...' if len(obj.question.question_text) > 50 else obj.question.question_text
    question_preview.short_description = 'Question'
    
    def question_details(self, obj):
        """Show full question details"""
        return format_html(
            '<div style="background: #f8f9fa; padding: 15px; border-radius: 5px;">'
            '<strong>Question:</strong> {}<br><br>'
            '<strong>Options:</strong><br>'
            'A: {}<br>'
            'B: {}<br>'
            '{}'
            '{}'
            '<br><strong>Correct Answer:</strong> <span style="color: green; font-weight: bold;">{}</span>'
            '</div>',
            obj.question.question_text,
            obj.question.option_a,
            obj.question.option_b,
            format_html('C: {}<br>', obj.question.option_c) if obj.question.option_c else '',
            format_html('D: {}<br>', obj.question.option_d) if obj.question.option_d else '',
            obj.question.correct_answer
        )
    question_details.short_description = 'Question Details'
    
    def quiz_points(self, obj):
        """Display quiz points: 1 point for correct, 0 for wrong"""
        return 1 if obj.is_correct else 0
    quiz_points.short_description = 'Quiz Points (1 = Correct)'
    
    def export_as_csv(self, request, queryset):
        """Export selected game sessions as CSV with 1 question = 1 point scoring"""
        import csv
        from django.http import HttpResponse
        from django.utils import timezone
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="game_sessions_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Student Name', 'RFID ID', 'Subject', 'Question', 'Correct Answer', 
                        'Student Answer', 'Quiz Points (1=Correct)', 'Game Score', 'Time Taken (s)', 'Answered At'])
        
        for session in queryset.select_related('student', 'subject', 'question').order_by('student__name', 'answered_at'):
            quiz_points = 1 if session.is_correct else 0
            writer.writerow([
                session.student.name,
                session.student.rfid_id or 'N/A',
                f"{session.subject.code} - {session.subject.name}",
                session.question.question_text[:100],
                session.question.correct_answer,
                'Correct' if session.is_correct else 'Wrong',
                quiz_points,
                session.game_score,
                round(session.time_taken_seconds, 2),
                session.answered_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        self.message_user(request, f"Exported {queryset.count()} game session(s) to CSV.")
        return response
    export_as_csv.short_description = "Export selected as CSV (1 question = 1 point)"
    
    def export_as_pdf(self, request, queryset):
        """Export selected game sessions as PDF with 1 question = 1 point scoring"""
        from django.http import HttpResponse
        from django.utils import timezone
        from reportlab.lib.pagesizes import letter, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER
        from django.db.models import Count, Sum, Case, When, IntegerField
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="game_sessions_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        
        doc = SimpleDocTemplate(response, pagesize=landscape(letter), topMargin=0.5*inch, bottomMargin=0.5*inch)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#1a237e'),
            spaceAfter=12,
            alignment=TA_CENTER,
        )
        
        elements.append(Paragraph("Game Session Quiz Scores Report (1 Question = 1 Point)", title_style))
        elements.append(Paragraph(f"Generated: {timezone.now().strftime('%B %d, %Y %I:%M %p')}", styles['Normal']))
        elements.append(Spacer(1, 0.3*inch))
        
        # Get student summary stats
        student_stats = queryset.values(
            'student__name', 'student__rfid_id', 'subject__code'
        ).annotate(
            total_questions=Count('id'),
            correct_count=Count(Case(When(is_correct=True, then=1), output_field=IntegerField())),
            quiz_points=Count(Case(When(is_correct=True, then=1), output_field=IntegerField())),
        ).order_by('student__name')
        
        # Summary table
        data = [['Student Name', 'RFID ID', 'Subject', 'Total Questions', 'Correct', 'Quiz Points']]
        for stat in student_stats:
            data.append([
                stat['student__name'],
                stat['student__rfid_id'] or 'N/A',
                stat['subject__code'],
                str(stat['total_questions']),
                str(stat['correct_count']),
                str(stat['quiz_points']),  # 1 point per correct answer
            ])
        
        table = Table(data, colWidths=[2.5*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        elements.append(table)
        
        doc.build(elements)
        
        self.message_user(request, f"Exported {len(student_stats)} student record(s) to PDF.")
        return response
    export_as_pdf.short_description = "Export selected as PDF (1 question = 1 point)"
    
    def get_queryset(self, request):
        """Filter game sessions so advisers only see sessions for their students"""
        qs = super().get_queryset(request).select_related('student', 'subject', 'question')
        if request.user.is_superuser:
            return qs
        # Check if user is an adviser
        if hasattr(request.user, 'adviser_profile'):
            # Filter by students assigned to this adviser
            return qs.filter(student__adviser=request.user.adviser_profile)
        return qs
    
    def has_add_permission(self, request):
        """Prevent manual creation of game sessions"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Make game sessions read-only"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion for superusers only"""
        return request.user.is_superuser


@admin.register(ExamSchedule)
class ExamScheduleAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'folder', 'exam_type', 'available_date', 'available_time', 
                    'deadline_date', 'notification_status', 'students_notified_count', 'is_active', 'created_by']
    list_filter = ['exam_type', 'is_active', 'notification_sent', 'available_date', 'subject', 'subject__semester']
    search_fields = ['title', 'description', 'subject__code', 'subject__name', 'folder__name']
    autocomplete_fields = ['subject', 'folder', 'created_by']
    actions = ['send_notifications', 'activate_schedules', 'deactivate_schedules']
    date_hierarchy = 'available_date'
    readonly_fields = ['notification_sent_at', 'students_notified_count', 'created_at', 'updated_at']
    list_per_page = 50
    
    fieldsets = (
        ('Exam Information', {
            'fields': ('exam_type', 'title', 'description', 'subject', 'folder', 'is_active')
        }),
        ('Schedule', {
            'fields': (('available_date', 'available_time'), ('deadline_date', 'deadline_time'))
        }),
        ('Notification Status', {
            'fields': ('notification_sent', 'notification_sent_at', 'students_notified_count'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        """Filter schedules so advisers only see schedules for their subjects"""
        qs = super().get_queryset(request).select_related('subject', 'folder', 'created_by')
        if request.user.is_superuser:
            return qs
        if hasattr(request.user, 'adviser_profile'):
            return qs.filter(
                Q(subject__instructor__adviser=request.user.adviser_profile) |
                Q(subject__adviser=request.user.adviser_profile)
            )
        if request.user.is_staff:
            return qs
        return qs.none()
    
    def save_model(self, request, obj, form, change):
        """Auto-set created_by if not set"""
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def notification_status(self, obj):
        """Display notification status with icon"""
        if obj.notification_sent:
            return format_html(
                '<span style="color: green;"><i class="bi bi-check-circle"></i> Sent on {}</span>',
                obj.notification_sent_at.strftime('%b %d, %Y %I:%M %p') if obj.notification_sent_at else 'Unknown'
            )
        return format_html('<span style="color: orange;"><i class="bi bi-exclamation-circle"></i> Not sent</span>')
    notification_status.short_description = 'Notification Status'
    
    def send_notifications(self, request, queryset):
        """Send notifications for selected exam schedules"""
        from .email_utils import send_exam_notification_emails
        
        sent_count = 0
        failed_count = 0
        
        for schedule in queryset:
            if schedule.notification_sent:
                messages.warning(request, f'Skipping "{schedule.title}" - notification already sent.')
                continue
            
            try:
                success_count, fail_count, results = send_exam_notification_emails(schedule, silent=True)
                sent_count += 1
                messages.success(request, f'Sent notifications for "{schedule.title}" to {success_count} students.')
            except Exception as e:
                failed_count += 1
                messages.error(request, f'Failed to send notifications for "{schedule.title}": {str(e)}')
        
        if sent_count > 0:
            messages.success(request, f'Successfully sent notifications for {sent_count} exam schedule(s).')
        if failed_count > 0:
            messages.error(request, f'Failed to send notifications for {failed_count} exam schedule(s).')
    
    send_notifications.short_description = "Send notifications to enrolled students"
    
    def activate_schedules(self, request, queryset):
        """Activate selected schedules"""
        updated = queryset.update(is_active=True)
        messages.success(request, f"Activated {updated} exam schedule(s).")
    activate_schedules.short_description = "Activate selected schedules"
    
    def deactivate_schedules(self, request, queryset):
        """Deactivate selected schedules"""
        updated = queryset.update(is_active=False)
        messages.success(request, f"Deactivated {updated} exam schedule(s).")
    deactivate_schedules.short_description = "Deactivate selected schedules"
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion for superusers and schedule creators"""
        if request.user.is_superuser:
            return True
        if obj and obj.created_by == request.user:
            return True
        return False


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'folder', 'attempt_count', 'exam_score', 'correct_answers', 'total_questions_answered', 'accuracy', 'last_attempt_at']
    list_filter = ['subject', 'folder', 'last_attempt_at', 'student__course', 'student__section']
    search_fields = ['student__name', 'student__rfid_id', 'subject__code', 'subject__name', 'folder__name']
    readonly_fields = ['student', 'folder', 'subject', 'attempt_count', 'highest_score', 'exam_score', 'last_attempt_at', 'total_questions_answered', 'correct_answers']
    date_hierarchy = 'last_attempt_at'
    list_per_page = 50
    actions = ['export_as_csv', 'export_as_pdf']
    
    fieldsets = (
        ('Student & Quiz Information', {
            'fields': ('student', 'subject', 'folder')
        }),
        ('Attempt Statistics', {
            'fields': ('attempt_count', 'exam_score', 'highest_score', 'total_questions_answered', 'correct_answers', 'last_attempt_at')
        }),
    )
    
    def exam_score(self, obj):
        """Display exam/quiz score as correct_answers (1 point per correct answer)"""
        return f"{obj.correct_answers}/{obj.total_questions_answered}"
    exam_score.short_description = 'Exam Score (1 pt/question)'
    
    def accuracy(self, obj):
        """Calculate accuracy percentage"""
        if obj.total_questions_answered > 0:
            return f"{round((obj.correct_answers / obj.total_questions_answered) * 100, 1)}%"
        return "N/A"
    accuracy.short_description = 'Accuracy'
    
    def export_as_csv(self, request, queryset):
        """Export quiz attempts as CSV with proper exam scoring"""
        import csv
        from django.http import HttpResponse
        from django.utils import timezone
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="quiz_attempts_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Student Name', 'RFID ID', 'Course', 'Section', 'Subject', 'Folder', 
                        'Exam Score', 'Correct Answers', 'Total Questions', 'Accuracy %', 
                        'Attempt Count', 'Last Attempt'])
        
        for attempt in queryset.select_related('student', 'student__course', 'student__section', 'subject', 'folder').order_by('student__name'):
            accuracy = round((attempt.correct_answers / attempt.total_questions_answered) * 100, 1) if attempt.total_questions_answered > 0 else 0
            writer.writerow([
                attempt.student.name,
                attempt.student.rfid_id or 'N/A',
                attempt.student.course.code if attempt.student.course else 'N/A',
                attempt.student.section.name if attempt.student.section else 'N/A',
                f"{attempt.subject.code} - {attempt.subject.name}",
                attempt.folder.name if attempt.folder else 'All Questions',
                f"{attempt.correct_answers}/{attempt.total_questions_answered}",
                attempt.correct_answers,
                attempt.total_questions_answered,
                f"{accuracy}%",
                attempt.attempt_count,
                attempt.last_attempt_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        self.message_user(request, f"Exported {queryset.count()} quiz attempt(s) to CSV.")
        return response
    export_as_csv.short_description = "Export selected as CSV (Exam Scores)"
    
    def export_as_pdf(self, request, queryset):
        """Export quiz attempts as PDF with proper exam scoring"""
        from django.http import HttpResponse
        from django.utils import timezone
        from reportlab.lib.pagesizes import letter, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="quiz_attempts_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        
        doc = SimpleDocTemplate(response, pagesize=landscape(letter), topMargin=0.5*inch, bottomMargin=0.5*inch)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#1a237e'),
            spaceAfter=12,
            alignment=TA_CENTER,
        )
        
        elements.append(Paragraph("Quiz/Exam Scores Report (1 Question = 1 Point)", title_style))
        elements.append(Paragraph(f"Generated: {timezone.now().strftime('%B %d, %Y %I:%M %p')}", styles['Normal']))
        elements.append(Spacer(1, 0.3*inch))
        
        # Data table
        data = [['Student Name', 'RFID ID', 'Subject', 'Folder', 'Exam Score', 'Accuracy', 'Attempts']]
        
        for attempt in queryset.select_related('student', 'subject', 'folder').order_by('student__name'):
            accuracy = round((attempt.correct_answers / attempt.total_questions_answered) * 100, 1) if attempt.total_questions_answered > 0 else 0
            data.append([
                attempt.student.name,
                attempt.student.rfid_id or 'N/A',
                attempt.subject.code,
                attempt.folder.name if attempt.folder else 'All',
                f"{attempt.correct_answers}/{attempt.total_questions_answered}",
                f"{accuracy}%",
                str(attempt.attempt_count),
            ])
        
        table = Table(data, colWidths=[2.2*inch, 1.2*inch, 1.2*inch, 1.5*inch, 1.2*inch, 1*inch, 0.8*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        elements.append(table)
        
        doc.build(elements)
        
        self.message_user(request, f"Exported {queryset.count()} quiz attempt(s) to PDF.")
        return response
    export_as_pdf.short_description = "Export selected as PDF (Exam Scores)"
    
    def get_queryset(self, request):
        """Filter quiz attempts so advisers only see attempts for their students"""
        qs = super().get_queryset(request).select_related('student', 'subject', 'folder')
        if request.user.is_superuser:
            return qs
        # Check if user is an adviser
        if hasattr(request.user, 'adviser_profile'):
            return qs.filter(student__adviser=request.user.adviser_profile)
        return qs
    
    def has_add_permission(self, request):
        """Prevent manual creation of quiz attempts"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Make quiz attempts read-only"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion for superusers only"""
        return request.user.is_superuser


@admin.register(QuizViolation)
class QuizViolationAdmin(admin.ModelAdmin):
    """Admin interface for quiz violations"""
    list_display = ['student_name', 'student_rfid', 'subject_code', 'folder_name', 'violation_type', 'violation_count', 'timestamp', 'session_id']
    list_filter = ['violation_type', 'timestamp', 'subject', 'folder']
    search_fields = ['student__name', 'student__rfid_id', 'student__student_id', 'session_key']
    readonly_fields = ['student', 'subject', 'folder', 'violation_type', 'violation_count', 'session_key', 'timestamp', 'additional_data']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']
    
    fieldsets = (
        ('Violation Information', {
            'fields': ('student', 'violation_type', 'violation_count', 'timestamp')
        }),
        ('Quiz Context', {
            'fields': ('subject', 'folder', 'session_key')
        }),
        ('Additional Data', {
            'fields': ('additional_data',),
            'classes': ('collapse',)
        }),
    )
    
    def student_name(self, obj):
        """Display student name"""
        return obj.student.name
    student_name.short_description = 'Student Name'
    student_name.admin_order_field = 'student__name'
    
    def student_rfid(self, obj):
        """Display student RFID"""
        return obj.student.rfid_id or 'N/A'
    student_rfid.short_description = 'RFID ID'
    student_rfid.admin_order_field = 'student__rfid_id'
    
    def subject_code(self, obj):
        """Display subject code"""
        return obj.subject.code if obj.subject else 'N/A'
    subject_code.short_description = 'Subject'
    subject_code.admin_order_field = 'subject__code'
    
    def folder_name(self, obj):
        """Display folder name"""
        return obj.folder.name if obj.folder else 'All Questions'
    folder_name.short_description = 'Folder'
    folder_name.admin_order_field = 'folder__name'
    
    def session_id(self, obj):
        """Display shortened session key"""
        if obj.session_key:
            return obj.session_key[:20] + '...' if len(obj.session_key) > 20 else obj.session_key
        return 'N/A'
    session_id.short_description = 'Session ID'
    
    def get_queryset(self, request):
        """Filter violations based on user permissions"""
        qs = super().get_queryset(request).select_related('student', 'subject', 'folder')
        
        # Superusers see all violations
        if request.user.is_superuser:
            return qs
        
        # Advisers see violations for their students
        if hasattr(request.user, 'adviser_profile'):
            return qs.filter(student__adviser=request.user.adviser_profile)
        
        return qs
    
    def has_add_permission(self, request):
        """Prevent manual creation of violations - they should come from the system"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Make violations read-only"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion for superusers only"""
        return request.user.is_superuser

@admin.register(UserActiveSession)
class UserActiveSessionAdmin(admin.ModelAdmin):
    """Admin interface for monitoring active user sessions"""
    list_display = ['user', 'session_key_short', 'ip_address', 'login_at', 'last_activity', 'is_active', 'user_type']
    list_filter = ['is_active', 'login_at', 'last_activity']
    search_fields = ['user__username', 'user__email', 'ip_address', 'session_key']
    readonly_fields = ['user', 'session_key', 'ip_address', 'user_agent', 'login_at', 'last_activity']
    date_hierarchy = 'login_at'
    
    fieldsets = (
        ('Session Information', {
            'fields': ('user', 'session_key', 'is_active')
        }),
        ('Login Details', {
            'fields': ('ip_address', 'user_agent', 'login_at', 'last_activity')
        }),
    )
    
    def session_key_short(self, obj):
        """Display shortened session key"""
        return f"{obj.session_key[:16]}..." if len(obj.session_key) > 16 else obj.session_key
    session_key_short.short_description = 'Session Key'
    
    def user_type(self, obj):
        """Display user type (Student/Adviser/Admin)"""
        if hasattr(obj.user, 'student_profile'):
            return format_html('<span style="color: blue;">Student</span>')
        elif hasattr(obj.user, 'adviser_profile'):
            return format_html('<span style="color: green;">Adviser</span>')
        elif obj.user.is_superuser:
            return format_html('<span style="color: red;">Admin</span>')
        else:
            return format_html('<span style="color: gray;">Staff</span>')
    user_type.short_description = 'User Type'
    
    def get_queryset(self, request):
        """Optimize query with select_related"""
        qs = super().get_queryset(request).select_related('user')
        return qs
    
    def has_add_permission(self, request):
        """Prevent manual creation - sessions are created automatically on login"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Allow superusers to change is_active status"""
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion for superusers only"""
        return request.user.is_superuser
    
    actions = ['invalidate_sessions', 'delete_inactive_sessions']
    
    def invalidate_sessions(self, request, queryset):
        """Mark selected sessions as inactive"""
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} session(s) marked as inactive.')
    invalidate_sessions.short_description = 'Invalidate selected sessions'
    
    def delete_inactive_sessions(self, request, queryset):
        """Delete all inactive sessions"""
        inactive = queryset.filter(is_active=False)
        count = inactive.count()
        inactive.delete()
        self.message_user(request, f'{count} inactive session(s) deleted.')
    delete_inactive_sessions.short_description = 'Delete inactive sessions'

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


@admin.register(StudentQuestionOrder)
class StudentQuestionOrderAdmin(admin.ModelAdmin):
    """Admin interface for student question shuffle orders"""
    list_display = ['student', 'folder', 'question_preview', 'position', 'created_at']
    list_filter = ['folder__subject', 'folder', 'created_at']
    search_fields = ['student__name', 'student__student_id', 'folder__name', 'question__question_text']
    readonly_fields = ['created_at']
    ordering = ['folder', 'student', 'position']
    list_per_page = 50
    
    fieldsets = (
        ('Student & Folder', {
            'fields': ('student', 'folder')
        }),
        ('Question Details', {
            'fields': ('question', 'position')
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def question_preview(self, obj):
        """Show preview of question text"""
        return obj.question.question_text[:60] + '...' if len(obj.question.question_text) > 60 else obj.question.question_text
    question_preview.short_description = 'Question'
    
    def has_add_permission(self, request):
        """Disable manual adding - should be created via shuffle action"""
        return False


@admin.register(BirthdayMessage)
class BirthdayMessageAdmin(admin.ModelAdmin):
    """Admin interface for birthday messages"""
    list_display = ['sender_display', 'to_student', 'message_preview', 'is_anonymous', 'created_at']
    list_filter = ['to_student', 'is_anonymous', 'created_at']
    search_fields = ['from_student__name', 'to_student__name', 'message']
    readonly_fields = ['created_at', 'from_student', 'to_student']
    date_hierarchy = 'created_at'
    list_per_page = 50

    fieldsets = (
        ('Birthday Wishes', {
            'fields': ('from_student', 'to_student', 'message', 'is_anonymous')
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

    def sender_display(self, obj):
        """Display sender name or 'Anonymous'"""
        if obj.is_anonymous:
            return format_html('<em style="color: #999;">🎉 Anonymous</em>')
        return obj.from_student.name
    sender_display.short_description = 'From'

    def message_preview(self, obj):
        """Show preview of message"""
        preview = obj.message[:60] + '...' if len(obj.message) > 60 else obj.message
        return preview
    message_preview.short_description = 'Message'

    def has_add_permission(self, request):
        """Disable manual adding - messages are created via form"""
        return False
