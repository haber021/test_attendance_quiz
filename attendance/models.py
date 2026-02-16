from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from django.core.validators import MinValueValidator, MaxValueValidator
import os
import secrets

class SystemSettings(models.Model):
    """System-wide settings"""
    semester_start_date = models.DateField(default=timezone.now)
    semester_end_date = models.DateField(default=timezone.now)
    class_start_time = models.TimeField(default='08:00:00')
    class_end_time = models.TimeField(default='17:00:00')
    grace_period_minutes = models.IntegerField(default=15, validators=[MinValueValidator(0)])
    late_threshold_minutes = models.IntegerField(default=30, validators=[MinValueValidator(0)])
    absent_threshold_percent = models.IntegerField(default=50, validators=[MinValueValidator(0), MaxValueValidator(100)])
    # Time validation settings
    enable_time_validation = models.BooleanField(default=True, help_text="Enable strict date/time validation for attendance")
    early_attendance_minutes = models.IntegerField(default=30, validators=[MinValueValidator(0)], help_text="Allow attendance this many minutes before class starts")
    late_attendance_minutes = models.IntegerField(default=60, validators=[MinValueValidator(0)], help_text="Allow attendance this many minutes after class ends")
    timeout_before_minutes = models.IntegerField(default=15, validators=[MinValueValidator(0)], help_text="Allow time-out this many minutes before class ends")
    email_notifications_enabled = models.BooleanField(default=True)
    auto_send_reports = models.BooleanField(default=True)
    send_warnings_after = models.IntegerField(default=3, validators=[MinValueValidator(1)])
    auto_backup_enabled = models.BooleanField(default=True)
    data_retention_years = models.IntegerField(default=5, validators=[MinValueValidator(1)])
    enable_timeout_display = models.BooleanField(default=True, help_text="Enable/Disable the TIME OUT feature display in scan interface")
    last_sync = models.DateTimeField(auto_now=True)
    # Academic year settings
    academic_year_start_date = models.DateField(null=True, blank=True, help_text="Start date of the academic year")
    academic_year_end_date = models.DateField(null=True, blank=True, help_text="End date of the academic year")
    current_academic_year = models.CharField(max_length=20, default='2025-2026', help_text="Formatted academic year label, e.g., 2025-2026")
    auto_archive_on_year_end = models.BooleanField(default=True, help_text="Automatically archive data at academic year end")
    last_rollover_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when academic year rollover last executed")
    last_semester_rollover_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when semester rollover last executed")
    # Admin pagination settings
    questions_per_page = models.IntegerField(default=50, validators=[MinValueValidator(10), MaxValueValidator(500)], help_text="Number of questions to display per page in admin panel")
    # Quiz/Question settings
    default_question_points = models.IntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(100)], help_text="Default points for each question (Range: 1-100)")
    
    class Meta:
        verbose_name_plural = "System Settings"
    
    def save(self, *args, **kwargs):
        # Ensure only one settings instance exists
        self.pk = 1
        super().save(*args, **kwargs)
        # Invalidate cache after saving (lazy import to avoid circular dependencies)
        try:
            from django.core.cache import cache
            cache.delete('system_settings')
        except ImportError:
            pass
    
    @classmethod
    def get_settings(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

    def get_current_year_label(self):
        """Return the current academic year label."""
        return self.current_academic_year or ''

class Course(models.Model):
    """Course model for organizing students and subjects by academic program"""
    code = models.CharField(max_length=50, unique=True, help_text="Course code (e.g., BSIT, BSCS)")
    name = models.CharField(max_length=200, help_text="Full course name (e.g., Bachelor of Science in Information Technology)")
    description = models.TextField(blank=True, default='', help_text="Optional course description")
    is_active = models.BooleanField(default=True, help_text="Whether this course is currently active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    class Meta:
        ordering = ['code']
        verbose_name_plural = "Courses"
        indexes = [
            models.Index(fields=['code', 'is_active']),
        ]

def adviser_profile_picture_path(instance, filename):
    """Generate file path for adviser profile pictures"""
    ext = filename.split('.')[-1]
    filename = f"{instance.employee_id or instance.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
    return f'adviser_profiles/{filename}'

class Adviser(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    employee_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    department = models.CharField(max_length=100, blank=True, default='')
    profile_picture = models.ImageField(upload_to=adviser_profile_picture_path, null=True, blank=True, help_text="Adviser profile picture")
    courses = models.ManyToManyField('Course', related_name='advisers', blank=True, help_text="Courses this adviser manages")
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='adviser_profile')
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.email})"
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = "Advisers"

class Instructor(models.Model):
    """Instructor model - instructors are designated to advisers"""
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True, null=True, blank=True)
    employee_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    adviser = models.ForeignKey('Adviser', on_delete=models.CASCADE, related_name='instructors', help_text="Adviser this instructor is designated to")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} (Assigned to: {self.adviser.name})"
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = "Instructors"
        indexes = [
            models.Index(fields=['adviser', 'is_active']),
        ]

class Section(models.Model):
    """Section model for organizing students into sections (A, B, C, etc.)"""
    code = models.CharField(max_length=20, unique=True, help_text="Section code (e.g., A, B, C)")
    name = models.CharField(max_length=100, help_text="Section name (e.g., Section A)")
    description = models.TextField(blank=True, default='', help_text="Optional section description")
    is_active = models.BooleanField(default=True, help_text="Whether this section is currently active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['code']
        verbose_name_plural = "Sections"
        indexes = [
            models.Index(fields=['code', 'is_active']),
        ]

def student_profile_picture_path(instance, filename):
    """Generate unique path for student profile pictures"""
    import time
    ext = filename.split('.')[-1].lower()
    # Use student ID and timestamp to ensure uniqueness and prevent duplicates
    timestamp = int(time.time() * 1000)  # milliseconds for more uniqueness
    filename = f"profile_{instance.id}_{instance.rfid_id}_{timestamp}.{ext}"
    return os.path.join('student_profiles', filename)

class Student(models.Model):
    YEAR_CHOICES = [
        ('1', '1st Year'),
        ('2', '2nd Year'),
        ('3', '3rd Year'),
        ('4', '4th Year'),
    ]
    
    rfid_id = models.CharField(max_length=50, unique=True, db_index=True)
    student_id = models.CharField(max_length=50, unique=True, null=True, blank=True, db_index=True)
    name = models.CharField(max_length=100)
    course = models.ForeignKey('Course', on_delete=models.PROTECT, related_name='students', help_text="Student's enrolled course")
    section = models.ForeignKey('Section', on_delete=models.PROTECT, related_name='students', null=True, blank=True, help_text="Student's section (A, B, C, etc.)")
    year = models.CharField(max_length=1, choices=YEAR_CHOICES, default='1', help_text="Student's current year level")
    email = models.EmailField()
    birthday = models.DateField(null=True, blank=True, help_text="Student's date of birth")
    email_opt_in = models.BooleanField(default=True, help_text="Allow this student to receive email notifications")
    is_regular = models.BooleanField(default=True, help_text="Regular students follow section-based subject filtering. Irregular students can enroll in all available subjects for the semester.")
    adviser = models.ForeignKey(Adviser, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='student_profile')
    profile_picture = models.ImageField(upload_to=student_profile_picture_path, null=True, blank=True, help_text="Student profile picture")
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.rfid_id})"
    
    def save(self, *args, **kwargs):
        """Optimize profile picture on save for faster loading"""
        # Check if profile_picture has changed
        profile_picture_changed = False
        old_picture_path = None
        if self.pk:
            try:
                old_instance = Student.objects.get(pk=self.pk)
                profile_picture_changed = old_instance.profile_picture != self.profile_picture
                if profile_picture_changed and old_instance.profile_picture:
                    try:
                        old_picture_path = old_instance.profile_picture.path
                    except Exception:
                        old_picture_path = None
            except Student.DoesNotExist:
                profile_picture_changed = True
        else:
            profile_picture_changed = bool(self.profile_picture)
        
        # Save first to ensure file is written to disk
        super().save(*args, **kwargs)
        
        # Optimize profile picture if it exists and has changed
        if self.profile_picture and profile_picture_changed:
            try:
                from PIL import Image
                import io
                from django.core.files.base import ContentFile
                
                # Open the image from the saved file path
                img = Image.open(self.profile_picture.path)
                
                # Convert RGBA to RGB if necessary
                if img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background
                
                # Resize if larger than 400x400 (more than enough for display)
                max_size = (400, 400)
                if img.height > max_size[1] or img.width > max_size[0]:
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # Save optimized image
                output = io.BytesIO()
                img.save(output, format='JPEG', quality=85, optimize=True)
                output.seek(0)
                
                # Get the original file name
                original_name = self.profile_picture.name
                
                # Update the file with optimized version
                self.profile_picture.save(
                    original_name,
                    ContentFile(output.read()),
                    save=False
                )
                # Save again to update the database record
                super().save(update_fields=['profile_picture'])
            except Exception as e:
                # Log the error for debugging but don't fail the save
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"Failed to optimize profile picture for student {self.id}: {str(e)}")
                # File is already saved, so we can continue

        # Delete old profile picture file if a new one replaced it or it was cleared
        if profile_picture_changed and old_picture_path:
            try:
                current_path = None
                try:
                    current_path = self.profile_picture.path if self.profile_picture else None
                except Exception:
                    current_path = None
                if old_picture_path != current_path and os.path.isfile(old_picture_path):
                    os.remove(old_picture_path)
            except Exception:
                # Silently ignore file removal issues
                pass
    
    def get_profile_picture_url(self):
        """Optimized method to get profile picture URL"""
        if self.profile_picture:
            return self.profile_picture.url
        return None
    
    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['rfid_id']),
        ]

class Subject(models.Model):
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=100)
    instructor = models.ForeignKey('Instructor', on_delete=models.PROTECT, related_name='subjects', null=True, blank=True, help_text="Instructor assigned to this subject")
    adviser = models.ForeignKey(Adviser, on_delete=models.CASCADE, related_name='subjects', null=True, blank=True, help_text="Adviser who created/owns this subject")
    course = models.ForeignKey('Course', on_delete=models.PROTECT, related_name='subjects', null=True, blank=True, help_text="Course this subject belongs to (optional for general subjects)")
    sections = models.ManyToManyField('Section', related_name='subjects', help_text="Sections this subject is available to - at least one section is required")
    course_code = models.CharField(max_length=50, blank=True, default='', help_text="Course code (e.g., BSIT, BSCS)")
    course_number = models.CharField(max_length=50, blank=True, default='', help_text="Course number (e.g., 101, 201)")
    schedule_days = models.CharField(max_length=50, blank=True, default='', help_text="e.g., Mon,Wed,Fri")
    schedule_time_start = models.TimeField(null=True, blank=True)
    schedule_time_end = models.TimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    SEMESTER_CHOICES = [
        ('1st Semester', '1st Semester'),
        ('2nd Semester', '2nd Semester'),
        ('Summer', 'Summer'),
    ]
    semester = models.CharField(max_length=20, choices=SEMESTER_CHOICES, default='1st Semester', help_text="Semester this subject is offered")

    def __str__(self):
        return f"{self.code} - {self.name}"
    
    class Meta:
        ordering = ['code']
        # Allow same code for different advisers, but unique per adviser
        unique_together = [['code', 'adviser']]

class SubjectSchedule(models.Model):
    """Weekly schedule entries for a subject (day of week and time)"""
    DAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]
    
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='schedules')
    day_of_week = models.IntegerField(choices=DAY_CHOICES, null=True, blank=True, help_text="Day of the week (0=Monday, 6=Sunday)")
    time_start = models.TimeField()
    time_end = models.TimeField()
    date = models.DateField(null=True, blank=True, help_text="Optional: Specific date override (for backward compatibility)")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        day_name = dict(self.DAY_CHOICES).get(self.day_of_week, 'Unknown')
        if self.date:
            return f"{self.subject.code} - {self.date} ({self.time_start} - {self.time_end})"
        return f"{self.subject.code} - {day_name} ({self.time_start} - {self.time_end})"
    
    def get_day_name(self):
        return dict(self.DAY_CHOICES).get(self.day_of_week, 'Unknown')
    
    class Meta:
        ordering = ['day_of_week', 'time_start']
        unique_together = ['subject', 'day_of_week', 'time_start']

class StudentSubject(models.Model):
    """Many-to-many relationship between students and subjects"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='subjects')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='students')
    academic_year = models.CharField(max_length=20, default='2025-2026')
    semester = models.CharField(max_length=20, default='1st Semester')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['student', 'subject', 'academic_year', 'semester']
        ordering = ['subject__code']

class QuestionFolder(models.Model):
    """Folders/Categories for organizing questions (e.g., Quiz 1, Quiz 2, Final Exam)"""
    name = models.CharField(max_length=100, help_text="Folder name (e.g., Quiz 1, Midterm, Final Exam)")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='question_folders', help_text="Subject this folder belongs to")
    description = models.TextField(blank=True, default='', help_text="Optional description of this folder")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_folders')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True, help_text="Whether this folder is active")
    timer_enabled = models.BooleanField(default=True, help_text="Enable timer for questions in this folder")
    time_limit_minutes = models.PositiveIntegerField(default=30, help_text="Time limit in minutes for completing the entire quiz (0 = no time limit)")
    show_answer_feedback = models.BooleanField(default=False, help_text="Show correct/incorrect answer feedback immediately")
    max_attempts = models.PositiveIntegerField(default=0, help_text="Maximum number of attempts allowed (0 = unlimited)")
    enable_next_button = models.BooleanField(default=False, help_text="Show Next button to manually navigate between questions (recommended when timer is disabled)")
    
    def __str__(self):
        return f"{self.subject.code} - {self.name}"
    
    class Meta:
        ordering = ['subject', 'name']
        unique_together = [['subject', 'name']]
        verbose_name = 'Question Folder'
        verbose_name_plural = 'Question Folders'
        indexes = [
            models.Index(fields=['subject', 'is_active']),
        ]


def question_image_path(instance, filename):
    """Generate path for question images"""
    ext = filename.split('.')[-1].lower()
    # Use subject code and question ID for organization
    subject_code = instance.subject.code if instance.subject else 'general'
    # Generate unique filename
    random_str = secrets.token_hex(4)
    timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
    filename = f"question_{subject_code}_{timestamp}_{random_str}.{ext}"

    return os.path.join('question_images', filename)


class Question(models.Model):
    """Educational questions for the Dinosaur Run game, linked to subjects"""
    QUESTION_TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('checkboxes', 'Checkboxes'),
        ('dropdown', 'Dropdown'),
        ('short_answer', 'Short Answer'),
        ('paragraph', 'Paragraph'),
        ('true_false', 'True/False'),
        ('calculation', 'Calculation'),
        ('concept', 'Concept Understanding'),
        ('application', 'Application'),
    ]
    
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]
    
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='questions', help_text="Subject this question belongs to")
    folder = models.ForeignKey(QuestionFolder, on_delete=models.CASCADE, null=True, blank=True, related_name='questions', help_text="Optional folder to organize this question (e.g., Quiz 1, Final Exam)")
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES, default='multiple_choice', help_text="Type of question")
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium', help_text="Difficulty level")
    question_text = models.TextField(help_text="The question text")
    
    # For multiple choice, checkboxes, dropdown, and true/false questions
    option_a = models.CharField(max_length=500, blank=True, help_text="Option A")
    option_b = models.CharField(max_length=500, blank=True, help_text="Option B")
    option_c = models.CharField(max_length=500, blank=True, help_text="Option C (optional)")
    option_d = models.CharField(max_length=500, blank=True, help_text="Option D (optional)")
    
    # For single answer questions (multiple choice, dropdown, true/false)
    correct_answer = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')], blank=True, help_text="Correct answer option (for single answer questions)")
    
    # For checkbox questions (multiple correct answers) - stores comma-separated values like "A,C,D"
    checkbox_answers = models.CharField(max_length=20, blank=True, help_text="Correct answers for checkboxes (comma-separated, e.g., 'A,C,D')")
    
    # For short answer and paragraph questions
    answer_text = models.TextField(blank=True, help_text="Expected answer text for short answer/paragraph questions")
    case_sensitive = models.BooleanField(default=False, help_text="Whether the answer is case-sensitive (for short answer)")

    # Image field for questions (optional)
    image = models.ImageField(upload_to=question_image_path, null=True, blank=True, help_text="Optional image for the question (diagram, chart, photo, etc.)")

    # Points for this question
    points = models.IntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(100)], help_text="Points for this question (1-100)")

    explanation = models.TextField(blank=True, help_text="Explanation of the correct answer (optional)")
    is_active = models.BooleanField(default=True, help_text="Whether this question is active and available in games")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_questions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        folder_name = f" [{self.folder.name}]" if self.folder else ""
        return f"{self.subject.code}{folder_name} - {self.get_question_type_display()} - {self.question_text[:50]}"
    
    def get_options_list(self):
        """Return options as a list of dictionaries for game use"""
        options = []
        
        # For checkboxes, get multiple correct answers
        if self.question_type == 'checkboxes':
            correct_keys = [ans.strip() for ans in self.checkbox_answers.split(',')] if self.checkbox_answers else []
            if self.option_a:
                options.append({'key': 'A', 'text': self.option_a, 'correct': 'A' in correct_keys})
            if self.option_b:
                options.append({'key': 'B', 'text': self.option_b, 'correct': 'B' in correct_keys})
            if self.option_c:
                options.append({'key': 'C', 'text': self.option_c, 'correct': 'C' in correct_keys})
            if self.option_d:
                options.append({'key': 'D', 'text': self.option_d, 'correct': 'D' in correct_keys})
        # For multiple choice, dropdown, true/false (single answer)
        elif self.question_type in ['multiple_choice', 'dropdown', 'true_false']:
            if self.option_a:
                options.append({'key': 'A', 'text': self.option_a, 'correct': self.correct_answer == 'A'})
            if self.option_b:
                options.append({'key': 'B', 'text': self.option_b, 'correct': self.correct_answer == 'B'})
            if self.option_c:
                options.append({'key': 'C', 'text': self.option_c, 'correct': self.correct_answer == 'C'})
            if self.option_d:
                options.append({'key': 'D', 'text': self.option_d, 'correct': self.correct_answer == 'D'})
        
        return options
    
    def get_correct_answers(self):
        """Return correct answer(s) based on question type"""
        if self.question_type == 'checkboxes':
            return [ans.strip() for ans in self.checkbox_answers.split(',')] if self.checkbox_answers else []
        elif self.question_type in ['short_answer', 'paragraph']:
            return self.answer_text
        else:
            return self.correct_answer
    
    def check_answer(self, user_answer):
        """Check if the provided answer is correct"""
        if self.question_type == 'checkboxes':
            # user_answer should be a list or comma-separated string
            if isinstance(user_answer, str):
                user_answer = [ans.strip() for ans in user_answer.split(',')]
            correct_answers = set(self.get_correct_answers())
            user_answers = set(user_answer)
            return correct_answers == user_answers
        elif self.question_type in ['short_answer', 'paragraph']:
            if self.case_sensitive:
                return user_answer.strip() == self.answer_text.strip()
            else:
                return user_answer.strip().lower() == self.answer_text.strip().lower()
        else:
            # For multiple choice, dropdown, true/false
            return user_answer == self.correct_answer
    
    class Meta:
        ordering = ['subject', 'folder', 'question_type', 'difficulty', 'created_at']
        indexes = [
            models.Index(fields=['subject', 'folder', 'question_type', 'difficulty', 'is_active']),
        ]

def absence_evidence_path(instance, filename):
    """Generate path for absence evidence files"""
    ext = filename.split('.')[-1]
    # Check if instance is AbsenceEvidence (has 'attendance' field)
    if hasattr(instance, 'attendance'):
        attendance_instance = instance.attendance
    else:
        # Assume instance is Attendance or Absent
        attendance_instance = instance

    student_id = attendance_instance.student.id
    subject_id = attendance_instance.subject.id
    date_str = attendance_instance.date.strftime('%Y-%m-%d')

    # Generate a unique filename
    random_str = secrets.token_hex(4)
    filename = f"absence_{student_id}_{subject_id}_{date_str}_{random_str}.{ext}"

    return os.path.join('absence_evidence', filename)


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('LATE', 'Late'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendances')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='attendances')
    # Optional link to the specific schedule slot (session) for this attendance
    schedule = models.ForeignKey('SubjectSchedule', on_delete=models.SET_NULL, null=True, blank=True, related_name='attendances')
    date = models.DateField()
    time = models.TimeField(null=True, blank=True, help_text="Legacy field - use time_in instead")
    time_in = models.TimeField(null=True, blank=True, help_text="Time when student checked in")
    time_out = models.TimeField(null=True, blank=True, help_text="Time when student checked out")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PRESENT')
    # If this attendance record was created or applied because of a CalendarEvent (e.g., holiday),
    # link it here so we can revert/delete it if the event is removed.
    calendar_event = models.ForeignKey('CalendarEvent', on_delete=models.SET_NULL, null=True, blank=True, related_name='applied_attendances')
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    notes = models.TextField(blank=True, default='')

    # Fields for absence justification
    reason = models.TextField(blank=True, default='', help_text="Reason for absence, if applicable")
    # evidence field removed, replaced with AbsenceEvidence model for multiple files
    # Academic year and archive flags
    academic_year = models.CharField(max_length=20, default='2025-2026', db_index=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    archive_year = models.CharField(max_length=20, blank=True, default='')
    archived_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.student.name} - {self.subject.code} - {self.date} - {self.status}"

    def save(self, *args, **kwargs):
        # Ensure academic_year is set to current settings if not provided
        if not self.academic_year:
            try:
                settings_obj = SystemSettings.get_settings()
                self.academic_year = settings_obj.get_current_year_label() or self.academic_year
            except Exception:
                pass
        super().save(*args, **kwargs)
    
    class Meta:
        # Allow multiple attendance records per subject/day by differentiating schedule slots
        # Enforce uniqueness per (student, subject, date, schedule) when schedule is set,
        # and preserve uniqueness per (student, subject, date) only when schedule is NULL
        ordering = ['-date', '-time_in']
        indexes = [
            models.Index(fields=['student', 'subject', 'date']),
            models.Index(fields=['schedule']),
            models.Index(fields=['date', 'status']),
        ]
        constraints = [
            # Unique when schedule is provided (multiple sessions per day)
            models.UniqueConstraint(
                fields=['student', 'subject', 'date', 'schedule'],
                name='unique_attendance_per_day_per_schedule',
            ),
            # Backward-compat: unique per day only for legacy/no-schedule records
            models.UniqueConstraint(
                fields=['student', 'subject', 'date'],
                condition=models.Q(schedule__isnull=True),
                name='unique_attendance_per_day_no_schedule',
            ),
        ]


class AbsenceEvidence(models.Model):
    """Model for multiple evidence files per attendance record"""
    EVIDENCE_STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('declined', 'Declined'),
    )

    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name='evidences')
    file = models.FileField(upload_to=absence_evidence_path, help_text="Evidence file (image or document)")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=EVIDENCE_STATUS_CHOICES, default='pending')
    declined_at = models.DateTimeField(null=True, blank=True)
    declined_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='declined_evidences')

    class Meta:
        ordering = ['uploaded_at']
        verbose_name = 'Absence Evidence'
        verbose_name_plural = 'Absence Evidences'

    def __str__(self):
        return f"Evidence for {self.attendance} - {self.file.name}"


class Absent(Attendance):
    """Proxy model for Attendance records with status 'ABSENT' to expose in admin separately."""
    
    def save(self, *args, **kwargs):
        self.status = 'ABSENT'
        super().save(*args, **kwargs)

    class Meta:
        proxy = True
        verbose_name = 'Absent'
        verbose_name_plural = 'Absences'

class EmailLog(models.Model):
    STATUS_CHOICES = [
        ('SENT', 'Sent'),
        ('FAILED', 'Failed'),
        ('PENDING', 'Pending'),
    ]
    
    TYPE_CHOICES = [
        ('SEMESTER', 'Semester Report'),
        ('WARNING', 'Warning'),
        ('DAILY', 'Daily Report'),
        ('CUSTOM', 'Custom'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='email_logs')
    email_to = models.EmailField()
    email_cc = models.EmailField(blank=True)
    email_bcc = models.EmailField(blank=True)
    subject = models.CharField(max_length=200)
    message_body = models.TextField()
    email_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='SEMESTER')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    sent_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['student', 'email_type']),
        ]
    
    def __str__(self):
        return f"{self.student.name} - {self.email_type} - {self.status}"

class EnrollmentRequest(models.Model):
    """Enrollment requests that need adviser confirmation"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='enrollment_requests')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='enrollment_requests')
    academic_year = models.CharField(max_length=20, default='2025-2026')
    semester = models.CharField(max_length=20, default='1st Semester')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_enrollments')
    notes = models.TextField(blank=True, default='', help_text="Optional notes from adviser")
    
    class Meta:
        ordering = ['-requested_at']
        # Only one pending request per student-subject-academic_year-semester combination
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'subject', 'academic_year', 'semester'],
                condition=models.Q(status='PENDING'),
                name='unique_pending_enrollment'
            )
        ]
        indexes = [
            models.Index(fields=['status', 'requested_at']),
            models.Index(fields=['student', 'status']),
        ]
    
    def __str__(self):
        return f"{self.student.name} - {self.subject.code} - {self.status}"

class PasswordResetToken(models.Model):
    """Token model for password reset functionality"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_tokens')
    token = models.CharField(max_length=100, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['token', 'used']),
            models.Index(fields=['user', 'used']),
        ]
    
    def __str__(self):
        return f"Password reset token for {self.user.username} - {self.token[:8]}..."
    
    @classmethod
    def generate_token(cls, user):
        """Generate a new password reset token for a user"""
        # Invalidate any existing unused tokens for this user
        cls.objects.filter(user=user, used=False).update(used=True)
        
        # Generate a secure random token
        token = secrets.token_urlsafe(48)
        
        # Set expiration to 24 hours from now
        expires_at = timezone.now() + timedelta(hours=24)
        
        # Create the token
        reset_token = cls.objects.create(
            user=user,
            token=token,
            expires_at=expires_at
        )
        
        return reset_token
    
    def is_valid(self):
        """Check if token is valid (not used and not expired)"""
        return not self.used and timezone.now() < self.expires_at
    
    def mark_as_used(self):
        """Mark token as used"""
        self.used = True
        self.save()


class CalendarEvent(models.Model):
    EVENT_TYPE_CHOICES = [
        ('holiday', 'Holiday'),
        ('event', 'Event'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=200)
    date = models.DateField(db_index=True)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES, default='event')
    description = models.TextField(blank=True, default='')
    # Optional: associate an event to a specific subject; if null, event is global
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, null=True, blank=True, related_name='calendar_events')
    # Optional: associate an event to a specific section; if null, event is for all sections
    section = models.ForeignKey('Section', on_delete=models.CASCADE, null=True, blank=True, related_name='calendar_events', help_text="Section this event applies to (if null, applies to all sections)")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_calendar_events')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', 'start_time']
        indexes = [
            models.Index(fields=['date', 'event_type']),
        ]

    def __str__(self):
        return f"{self.title} - {self.date} ({self.event_type})"


class FeatureSuggestion(models.Model):
    """Student-submitted feature suggestions / feedback"""
    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('REVIEWED', 'Reviewed'),
        ('IMPLEMENTED', 'Implemented'),
        ('REJECTED', 'Rejected'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='feature_suggestions')
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Feature Suggestion'
        verbose_name_plural = 'Feature Suggestions'

    def __str__(self):
        return f"{self.title} ({self.student.name})"


class GameSession(models.Model):
    """Track student answers in the Dinosaur Run game"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='game_sessions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='game_answers')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='game_answers')
    is_correct = models.BooleanField(help_text="Whether the student answered correctly")
    answered_at = models.DateTimeField(auto_now_add=True)
    game_score = models.IntegerField(default=0, help_text="Game score at the time of answering")
    time_taken_seconds = models.FloatField(default=0, help_text="Time taken to answer in seconds")

    class Meta:
        ordering = ['-answered_at']
        verbose_name = 'Game Session'
        verbose_name_plural = 'Game Sessions'
        indexes = [
            models.Index(fields=['student', 'subject', 'is_correct']),
            models.Index(fields=['answered_at']),
        ]

    def __str__(self):
        return f"{self.student.name} - {self.question.subject.code} - {'Correct' if self.is_correct else 'Wrong'}"


class QuizAttempt(models.Model):
    """Track quiz attempts per student per folder with highest scores"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='quiz_attempts')
    folder = models.ForeignKey(QuestionFolder, on_delete=models.CASCADE, related_name='attempts', null=True, blank=True, help_text="Optional: Track attempts for specific folder")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='quiz_attempts', help_text="Subject this attempt belongs to")
    attempt_count = models.PositiveIntegerField(default=0, help_text="Number of times student has attempted this quiz")
    highest_score = models.IntegerField(default=0, help_text="Highest score achieved across all attempts")
    last_attempt_at = models.DateTimeField(auto_now=True, help_text="Last time student attempted this quiz")
    total_questions_answered = models.PositiveIntegerField(default=0, help_text="Total questions answered in the highest score attempt")
    correct_answers = models.PositiveIntegerField(default=0, help_text="Correct answers in the highest score attempt")
    
    class Meta:
        ordering = ['-last_attempt_at']
        verbose_name = 'Quiz Attempt'
        verbose_name_plural = 'Quiz Attempts'
        unique_together = [['student', 'folder', 'subject']]
        indexes = [
            models.Index(fields=['student', 'folder']),
            models.Index(fields=['student', 'subject']),
        ]
    
    def __str__(self):
        folder_name = self.folder.name if self.folder else "All Questions"
        return f"{self.student.name} - {self.subject.code} - {folder_name} (Attempts: {self.attempt_count}, Best: {self.highest_score})"


class ExamSchedule(models.Model):
    """Schedule exams/quizzes with automatic notifications to enrolled students"""
    EXAM_TYPE_CHOICES = [
        ('quiz', 'Quiz'),
        ('exam', 'Exam'),
        ('midterm', 'Midterm Exam'),
        ('final', 'Final Exam'),
    ]
    
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='exam_schedules', help_text="Subject for this exam/quiz")
    folder = models.ForeignKey(QuestionFolder, on_delete=models.CASCADE, related_name='exam_schedules', null=True, blank=True, help_text="Question folder for this exam/quiz")
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPE_CHOICES, default='quiz', help_text="Type of assessment")
    title = models.CharField(max_length=200, help_text="Exam/Quiz title (e.g., 'Week 5 Quiz', 'Midterm Exam')")
    description = models.TextField(blank=True, help_text="Optional description or instructions")
    
    # Scheduling fields
    available_date = models.DateField(help_text="Date when exam/quiz becomes available")
    available_time = models.TimeField(help_text="Time when exam/quiz becomes available")
    deadline_date = models.DateField(null=True, blank=True, help_text="Optional deadline date")
    deadline_time = models.TimeField(null=True, blank=True, help_text="Optional deadline time")
    
    # Notification tracking
    notification_sent = models.BooleanField(default=False, help_text="Whether notification has been sent to students")
    notification_sent_at = models.DateTimeField(null=True, blank=True, help_text="When notification was sent")
    students_notified_count = models.IntegerField(default=0, help_text="Number of students who received the notification")
    
    # Settings
    is_active = models.BooleanField(default=True, help_text="Whether this exam/quiz is active")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_exam_schedules')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-available_date', '-available_time']
        verbose_name = 'Exam Schedule'
        verbose_name_plural = 'Exam Schedules'
        indexes = [
            models.Index(fields=['subject', 'available_date']),
            models.Index(fields=['notification_sent', 'available_date']),
        ]
    
    def __str__(self):
        return f"{self.subject.code} - {self.title} ({self.available_date} {self.available_time})"
    
    def get_scheduled_datetime(self):
        """Return datetime object for scheduled date/time"""
        from datetime import datetime
        return datetime.combine(self.available_date, self.available_time)
    
    def is_available_now(self):
        """Check if exam/quiz is currently available"""
        now = timezone.now()
        scheduled_dt = timezone.make_aware(self.get_scheduled_datetime())
        
        if not self.is_active:
            return False
            
        if now < scheduled_dt:
            return False
            
        if self.deadline_date and self.deadline_time:
            deadline_dt = timezone.make_aware(
                timezone.datetime.combine(self.deadline_date, self.deadline_time)
            )
            if now > deadline_dt:
                return False
        
        return True

class QuizReviewSession(models.Model):
    """Store quiz review session data to preserve answers during network refresh"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='review_sessions')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='review_sessions')
    folder = models.ForeignKey(QuestionFolder, on_delete=models.CASCADE, null=True, blank=True, related_name='review_sessions')
    session_key = models.CharField(max_length=100, unique=True, help_text="Unique session identifier")
    answers_data = models.JSONField(help_text="Stored answers and questions data")
    player_state = models.JSONField(help_text="Player state including score and question index")
    timer_data = models.JSONField(null=True, blank=True, help_text="Timer and game state")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(help_text="Session expiration time")
    
    # Additional fields for active quiz auto-save
    is_active_quiz = models.BooleanField(default=False, help_text="True if this is an active quiz session being auto-saved")
    question_bank = models.JSONField(null=True, blank=True, help_text="Question bank for quiz recovery")
    used_question_ids = models.JSONField(null=True, blank=True, help_text="IDs of used questions")
    current_question_index = models.IntegerField(default=0, help_text="Current question index for recovery")
    
    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Quiz Review Session'
        verbose_name_plural = 'Quiz Review Sessions'
        indexes = [
            models.Index(fields=['student', 'session_key']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"{self.student.name} - {self.subject.code} - {self.session_key[:20]}"
    
    def is_expired(self):
        """Check if session has expired"""
        return timezone.now() > self.expires_at


class QuizViolation(models.Model):
    """Track quiz violations (tab switching, etc.) during exams"""
    VIOLATION_TYPES = [
        ('tab_switch', 'Tab Switch'),
        ('window_blur', 'Window Blur'),
        ('copy_paste', 'Copy/Paste Attempt'),
        ('screenshot', 'Screenshot Attempt'),
        ('other', 'Other'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='quiz_violations')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='quiz_violations', null=True, blank=True)
    folder = models.ForeignKey(QuestionFolder, on_delete=models.CASCADE, related_name='quiz_violations', null=True, blank=True)
    violation_type = models.CharField(max_length=20, choices=VIOLATION_TYPES, default='tab_switch')
    violation_count = models.PositiveIntegerField(default=1, help_text="Number of times this violation occurred in this session")
    session_key = models.CharField(max_length=255, null=True, blank=True, help_text="Session identifier for tracking multiple violations")
    timestamp = models.DateTimeField(auto_now_add=True)
    additional_data = models.JSONField(null=True, blank=True, help_text="Additional metadata about the violation")
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Quiz Violation'
        verbose_name_plural = 'Quiz Violations'
        indexes = [
            models.Index(fields=['student', 'violation_type']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['session_key']),
        ]
    
    def __str__(self):
        subject_str = f" - {self.subject.code}" if self.subject else ""
        return f"{self.student.name}{subject_str} - {self.get_violation_type_display()} (Count: {self.violation_count}) - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"


class UserActiveSession(models.Model):
    """Track active user sessions for single sign-on enforcement"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='active_sessions')
    session_key = models.CharField(max_length=40, unique=True, help_text="Django session key")
    ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="IP address of the session")
    user_agent = models.TextField(blank=True, default='', help_text="Browser/device information")
    login_at = models.DateTimeField(auto_now_add=True, help_text="When the user logged in")
    last_activity = models.DateTimeField(auto_now=True, help_text="Last activity timestamp")
    is_active = models.BooleanField(default=True, help_text="Whether session is currently active")
    
    class Meta:
        ordering = ['-login_at']
        verbose_name = 'Active User Session'
        verbose_name_plural = 'Active User Sessions'
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['session_key']),
            models.Index(fields=['last_activity']),
        ]
    
    def __str__(self):
        username = self.user.username
        return f"{username} - Session {self.session_key[:8]}... (Active: {self.is_active})"


class CrossDeviceQuizState(models.Model):
    """
    Store quiz state for cross-device continuity.
    Allows students to continue quiz from laptop, mobile, or any device.
    """
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='quiz_states')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='quiz_states')
    folder = models.ForeignKey(QuestionFolder, on_delete=models.CASCADE, null=True, blank=True, related_name='quiz_states')
    
    # Unique identifier (not tied to browser session)
    state_key = models.CharField(max_length=100, unique=True, help_text="Unique state key for this quiz attempt")
    
    # Quiz state data
    current_question_index = models.IntegerField(default=0, help_text="Current question number (0-based)")
    question_bank = models.JSONField(help_text="All questions in this quiz attempt")
    used_question_ids = models.JSONField(default=list, help_text="Question IDs already shown")
    answers_data = models.JSONField(default=dict, help_text="Student's answers {question_id: selected_choice}")
    
    # Score tracking
    current_score = models.IntegerField(default=0, help_text="Current score")
    correct_count = models.IntegerField(default=0, help_text="Number of correct answers")
    wrong_count = models.IntegerField(default=0, help_text="Number of wrong answers")
    
    # Timer state
    time_started = models.DateTimeField(auto_now_add=True, help_text="When quiz was started")
    time_remaining_seconds = models.IntegerField(null=True, blank=True, help_text="Remaining time in seconds")
    last_updated = models.DateTimeField(auto_now=True, help_text="Last time state was updated")
    
    # Device tracking (for debugging)
    last_device_info = models.TextField(blank=True, default='', help_text="Last device used (user agent)")
    last_ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="Last IP address")
    
    # Status
    is_completed = models.BooleanField(default=False, help_text="Whether quiz is completed")
    is_active = models.BooleanField(default=True, help_text="Whether this state is active (not expired)")
    expires_at = models.DateTimeField(help_text="When this state expires")
    
    class Meta:
        ordering = ['-last_updated']
        verbose_name = 'Cross-Device Quiz State'
        verbose_name_plural = 'Cross-Device Quiz States'
        indexes = [
            models.Index(fields=['student', 'subject', 'is_active']),
            models.Index(fields=['state_key']),
            models.Index(fields=['is_completed', 'is_active']),
            models.Index(fields=['expires_at']),
        ]
        # One active quiz per student per subject/folder
        unique_together = [['student', 'subject', 'folder', 'is_active']]
    
    def __str__(self):
        folder_name = self.folder.name if self.folder else "All Questions"
        status = "Completed" if self.is_completed else f"In Progress ({self.current_question_index + 1}/{len(self.question_bank)})"
        return f"{self.student.name} - {self.subject.code} - {folder_name} - {status}"
    
    def is_expired(self):
        """Check if quiz state has expired"""
        return timezone.now() > self.expires_at
    
    def get_progress_percentage(self):
        """Calculate completion percentage"""
        if not self.question_bank:
            return 0
        return int((self.current_question_index / len(self.question_bank)) * 100)


class StudentQuestionOrder(models.Model):
    """Store shuffled question order for each student per folder"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='question_orders')
    folder = models.ForeignKey(QuestionFolder, on_delete=models.CASCADE, related_name='student_orders')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='student_positions')
    position = models.PositiveIntegerField(help_text="Position of this question in the student's quiz")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['folder', 'student', 'position']
        unique_together = [['student', 'folder', 'question'], ['student', 'folder', 'position']]
        indexes = [
            models.Index(fields=['student', 'folder', 'position']),
        ]
    
    def __str__(self):
        return f"{self.student.name} - {self.folder.name} - Q{self.position}: {self.question.question_text[:30]}"


class BirthdayMessage(models.Model):
    """Store birthday messages from classmates"""
    from_student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='birthday_messages_sent')
    to_student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='birthday_messages_received')
    message = models.TextField(max_length=500, help_text="Birthday message (max 500 characters)")
    created_at = models.DateTimeField(auto_now_add=True)
    is_anonymous = models.BooleanField(default=False, help_text="Whether to hide sender's name")

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Birthday Message'
        verbose_name_plural = 'Birthday Messages'
        indexes = [
            models.Index(fields=['to_student', '-created_at']),
            models.Index(fields=['from_student', '-created_at']),
            models.Index(fields=['to_student', 'created_at']),
        ]

    def __str__(self):
        sender_name = "Anonymous" if self.is_anonymous else self.from_student.name
        return f"{sender_name} → {self.to_student.name}: {self.message[:50]}"

    def get_sender_name(self):
        """Get sender name, respecting anonymous setting"""
        if self.is_anonymous:
            return "🎉 A Secret Admirer"
        return self.from_student.name