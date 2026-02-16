from django import forms
from .models import FeatureSuggestion, Question, Subject, QuestionFolder, ExamSchedule


class FeatureSuggestionForm(forms.ModelForm):
    class Meta:
        model = FeatureSuggestion
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 200}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }
        labels = {
            'title': 'Title',
            'description': 'Description',
        }


class QuestionSetupForm(forms.Form):
    """Form for selecting subject and folder before creating questions"""
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(),
        required=True,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'required': True
        }),
        label='Subject'
    )
    folder = forms.ModelChoiceField(
        queryset=QuestionFolder.objects.none(),
        required=True,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'required': True
        }),
        label='Folder',
        help_text='Please select a folder to organize your questions'
    )
    
    def __init__(self, *args, **kwargs):
        from django.db.models import Q
        user = kwargs.pop('user', None)
        super(QuestionSetupForm, self).__init__(*args, **kwargs)
        
        # Filter subjects based on user permissions
        if user:
            if user.is_superuser:
                self.fields['subject'].queryset = Subject.objects.all().order_by('code')
            elif hasattr(user, 'adviser_profile'):
                self.fields['subject'].queryset = Subject.objects.filter(
                    Q(instructor__adviser=user.adviser_profile) | Q(adviser=user.adviser_profile)
                ).distinct().order_by('code')
            elif user.is_staff:
                self.fields['subject'].queryset = Subject.objects.all().order_by('code')
            else:
                self.fields['subject'].queryset = Subject.objects.none()
        else:
            self.fields['subject'].queryset = Subject.objects.all().order_by('code')
        
        # Show all active folders (will be filtered dynamically with JavaScript)
        self.fields['folder'].queryset = QuestionFolder.objects.filter(is_active=True).order_by('name')


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['question_type', 'question_text', 'image',
                  'option_a', 'option_b', 'option_c', 'option_d', 
                  'correct_answer', 'points', 'explanation', 'is_active']
        widgets = {
            'question_type': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'question_text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter the question text...',
                'required': True
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'option_a': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Option A (Required)'
            }),
            'option_b': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Option B (Required)'
            }),
            'option_c': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Option C (Optional)'
            }),
            'option_d': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Option D (Optional)'
            }),
            'correct_answer': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'points': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '100',
                'placeholder': 'Points (1-100)'
            }),
            'explanation': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional: Explain why this is the correct answer...'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
        labels = {
            'question_type': 'Question Type',
            'question_text': 'Question',
            'image': 'Question Image (Optional)',
            'option_a': 'Option A',
            'option_b': 'Option B',
            'option_c': 'Option C',
            'option_d': 'Option D',
            'correct_answer': 'Correct Answer',
            'points': 'Points',
            'explanation': 'Explanation',
            'is_active': 'Active (Available for games)'
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super(QuestionForm, self).__init__(*args, **kwargs)
        
        # Set default points from SystemSettings for new questions
        if not self.instance.pk:  # Only for new questions
            from .models import SystemSettings
            try:
                settings = SystemSettings.get_settings()
                self.initial['points'] = settings.default_question_points
            except:
                self.initial['points'] = 1  # Fallback default
        
        # Set default values for True/False questions
        if self.instance and self.instance.question_type == 'true_false':
            if not self.instance.option_a:
                self.initial['option_a'] = 'True'
            if not self.instance.option_b:
                self.initial['option_b'] = 'False'
        
        # Make option_a and option_b NOT required in the form widget
        # We'll handle validation in clean() method based on question type
        self.fields['option_a'].widget.attrs['required'] = False
        self.fields['option_b'].widget.attrs['required'] = False
    
    def clean(self):
        cleaned_data = super().clean()
        question_type = cleaned_data.get('question_type')
        correct_answer = cleaned_data.get('correct_answer')
        option_a = cleaned_data.get('option_a')
        option_b = cleaned_data.get('option_b')
        option_c = cleaned_data.get('option_c')
        option_d = cleaned_data.get('option_d')
        
        # Validate based on question type
        if question_type == 'true_false':
            # For True/False, set options automatically if empty
            if not option_a:
                cleaned_data['option_a'] = 'True'
            if not option_b:
                cleaned_data['option_b'] = 'False'
            # Clear C and D for True/False questions
            cleaned_data['option_c'] = ''
            cleaned_data['option_d'] = ''
            # Validate correct answer is only A or B
            if correct_answer not in ['A', 'B']:
                raise forms.ValidationError("For True/False questions, the correct answer must be A (True) or B (False).")
        else:
            # For other question types, require at least A and B
            if not option_a:
                raise forms.ValidationError("Option A is required.")
            if not option_b:
                raise forms.ValidationError("Option B is required.")
        
        # Validate that the correct answer has a corresponding option
        if correct_answer == 'C' and not option_c:
            raise forms.ValidationError("You selected C as the correct answer, but Option C is empty.")
        
        if correct_answer == 'D' and not option_d:
            raise forms.ValidationError("You selected D as the correct answer, but Option D is empty.")
        
        return cleaned_data


class ExamScheduleForm(forms.ModelForm):
    """Form for scheduling exams/quizzes with automatic notifications"""
    
    class Meta:
        model = ExamSchedule
        fields = ['subject', 'folder', 'exam_type', 'title', 'description',
                  'available_date', 'available_time', 'deadline_date', 'deadline_time', 'is_active']
        widgets = {
            'subject': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'folder': forms.Select(attrs={
                'class': 'form-select'
            }),
            'exam_type': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Week 5 Quiz, Midterm Exam',
                'required': True
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional: Add instructions or notes for students...'
            }),
            'available_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': True
            }),
            'available_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
                'required': True
            }),
            'deadline_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'deadline_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
        labels = {
            'subject': 'Subject',
            'folder': 'Question Folder (Optional)',
            'exam_type': 'Assessment Type',
            'title': 'Title',
            'description': 'Description/Instructions',
            'available_date': 'Available Date',
            'available_time': 'Available Time',
            'deadline_date': 'Deadline Date (Optional)',
            'deadline_time': 'Deadline Time (Optional)',
            'is_active': 'Active'
        }
    
    def __init__(self, *args, **kwargs):
        from django.db.models import Q
        user = kwargs.pop('user', None)
        super(ExamScheduleForm, self).__init__(*args, **kwargs)
        
        # Filter subjects based on user permissions
        if user:
            if user.is_superuser:
                self.fields['subject'].queryset = Subject.objects.all().order_by('code')
            elif hasattr(user, 'adviser_profile'):
                self.fields['subject'].queryset = Subject.objects.filter(
                    Q(instructor__adviser=user.adviser_profile) | Q(adviser=user.adviser_profile)
                ).distinct().order_by('code')
            elif user.is_staff:
                self.fields['subject'].queryset = Subject.objects.all().order_by('code')
            else:
                self.fields['subject'].queryset = Subject.objects.none()
        else:
            self.fields['subject'].queryset = Subject.objects.all().order_by('code')
        
        # Show all active folders
        self.fields['folder'].queryset = QuestionFolder.objects.filter(is_active=True).order_by('name')
    
    def clean(self):
        cleaned_data = super().clean()
        available_date = cleaned_data.get('available_date')
        available_time = cleaned_data.get('available_time')
        deadline_date = cleaned_data.get('deadline_date')
        deadline_time = cleaned_data.get('deadline_time')
        
        # Validate that if deadline is provided, both date and time are set
        if (deadline_date and not deadline_time) or (deadline_time and not deadline_date):
            raise forms.ValidationError("Both deadline date and time must be provided together, or leave both empty.")
        
        # Validate that deadline is after available date/time
        if available_date and available_time and deadline_date and deadline_time:
            from datetime import datetime
            available_dt = datetime.combine(available_date, available_time)
            deadline_dt = datetime.combine(deadline_date, deadline_time)
            
            if deadline_dt <= available_dt:
                raise forms.ValidationError("Deadline must be after the available date and time.")
        
        return cleaned_data

