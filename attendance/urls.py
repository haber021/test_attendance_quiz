from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('reset-password/<str:token>/', views.reset_password_view, name='reset_password'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('admin/features/', views.admin_features_view, name='admin_features'),
    
    # Student Management
    path('students/', views.student_list, name='student_list'),
    path('students/add/', views.student_add, name='student_add'),
    path('students/<int:student_id>/edit/', views.student_edit, name='student_edit'),
    path('students/<int:student_id>/delete/', views.student_delete, name='student_delete'),
    path('students/import-csv/', views.student_import_csv, name='student_import_csv'),
    path('students/export-csv/', views.student_export_csv, name='student_export_csv'),
    
    # Subject Management
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/add/', views.subject_add, name='subject_add'),
    path('subjects/<int:subject_id>/edit/', views.subject_edit, name='subject_edit'),
    path('subjects/<int:subject_id>/delete/', views.subject_delete, name='subject_delete'),
    path('subjects/<int:subject_id>/assign-students/', views.assign_students_to_subject, name='assign_students'),
    
    # Section Management
    path('sections/', views.section_list, name='section_list'),
    path('sections/add/', views.section_add, name='section_add'),
    path('sections/<int:section_id>/edit/', views.section_edit, name='section_edit'),
    path('sections/<int:section_id>/delete/', views.section_delete, name='section_delete'),
    
    # RFID Attendance Scan
    path('scan/', views.scan_view, name='scan'),
    path('scan/manual-entry/', views.manual_entry, name='manual_entry'),
    
    # Attendance Logs
    path('attendance-logs/', views.attendance_logs, name='attendance_logs'),
    path('attendance-logs/export-csv/', views.attendance_logs_export_csv, name='attendance_logs_export_csv'),
    
    # Student Attendance Summary
    path('student-summary/', views.student_attendance_summary, name='student_summary'),
    path('student-summary/<int:student_id>/', views.student_attendance_summary, name='student_summary_detail'),
    path('bulk-send-emails/', views.bulk_send_emails, name='bulk_send_emails'),
    path('student-summary/send-adviser-pdf/', views.send_student_summary_pdf_to_adviser, name='send_student_summary_pdf_to_adviser'),
    
    # Semester Report
    path('semester-report/<int:student_id>/', views.semester_report, name='semester_report'),
    
    # Email
    path('email-preview/<int:student_id>/', views.email_preview, name='email_preview'),
    path('email-logs/', views.email_logs, name='email_logs'),
    path('email-logs/export/', views.email_logs_export_csv, name='email_logs_export_csv'),
    path('email-logs/<int:log_id>/resend/', views.email_resend, name='email_resend'),
    
    # Settings
    path('settings/', views.settings_view, name='settings'),
    path('settings/semester-reset/', views.semester_reset, name='semester_reset'),
    
    # Profile
    path('profile/', views.profile_view, name='profile'),
    
    # Real-time Monitoring
    path('live-monitor/', views.live_monitor, name='live_monitor'),
    path('api/live-monitor/', views.live_monitor_api, name='live_monitor_api'),
    
    # Mobile View
    path('mobile/', views.mobile_scan, name='mobile_scan'),
    
    # Public Student View
    path('student-view/', views.student_view, name='student_view'),
    
    # Student Login and Dashboard
    path('student/register/', views.student_register, name='student_register'),
    path('student/login/', views.student_login, name='student_login'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/absences/', views.student_absences, name='student_absences'),
    path('student/absences/<int:attendance_id>/justify/', views.student_justify_absence, name='student_justify_absence'),
    path('student/enroll-subjects/', views.student_enroll_subjects, name='student_enroll_subjects'),
    path('student/features/', views.student_features_view, name='student_features'),
    path('student/suggest/', views.student_suggest_feature, name='student_suggest_feature'),
    path('student/profile/', views.student_profile_view, name='student_profile'),
    path('student/history/', views.student_history, name='student_history'),
    path('api/student/update-birthday/', views.update_student_birthday, name='update_student_birthday'),
    path('api/student/save-birthday-message/', views.save_birthday_message, name='save_birthday_message'),
    path('api/student/get-birthday-messages/', views.get_birthday_messages, name='get_birthday_messages'),
    path('student/birthday-messages/', views.student_birthday_messages, name='student_birthday_messages'),
    path('student/answer-statistics/', views.student_answer_statistics, name='student_answer_statistics'),
    path('student/quiz-attempt/<int:attempt_id>/', views.quiz_attempt_detail, name='quiz_attempt_detail'),
    path('student/logout/', views.student_logout, name='student_logout'),
    path('student/dino-game/', views.dino_game, name='dino_game'),
    path('api/dino-game/questions/', views.dino_game_questions_api, name='dino_game_questions_api'),
    path('api/dino-game/save-answer/', views.dino_game_save_answer, name='dino_game_save_answer'),
    path('api/dino-game/batch-save-answers/', views.dino_game_batch_save_answers, name='dino_game_batch_save_answers'),
    path('api/dino-game/complete-quiz/', views.dino_game_complete_quiz, name='dino_game_complete_quiz'),
    path('api/dino-game/save-quiz-session/', views.save_quiz_session, name='save_quiz_session'),
    path('api/dino-game/save-review-session/', views.save_quiz_review_session, name='save_quiz_review_session'),
    path('api/dino-game/get-review-session/', views.get_quiz_review_session, name='get_quiz_review_session'),
    path('api/dino-game/clear-review-session/', views.clear_quiz_review_session, name='clear_quiz_review_session'),
    
    # Cross-Device Quiz State APIs
    path('api/quiz/save-state/', views.save_cross_device_quiz_state, name='save_cross_device_quiz_state'),
    path('api/quiz/load-state/', views.load_cross_device_quiz_state, name='load_cross_device_quiz_state'),
    path('api/quiz/complete/', views.complete_cross_device_quiz, name='complete_cross_device_quiz'),
    
    path('api/dino-game/log-violation/', views.dino_game_log_violation, name='dino_game_log_violation'),
    path('api/dino-game/get-violation-count/', views.dino_game_get_violation_count, name='dino_game_get_violation_count'),
    path('api/dino-game/get-violations/', views.dino_game_get_violations, name='dino_game_get_violations'),
    path('api/dino-game/screenshot-protection/', views.dino_game_screenshot_protection, name='dino_game_screenshot_protection'),
    path('api/dino-game/log-screenshot/', views.dino_game_log_screenshot_attempt, name='dino_game_log_screenshot'),
    path('api/dino-game/get-screenshot-count/', views.dino_game_get_screenshot_count, name='dino_game_get_screenshot_count'),
    path('api/dino-game/subjects/', views.dino_game_subjects_api, name='dino_game_subjects_api'),
    
    # Adviser Enrollment Confirmation
    path('adviser/enrollment-requests/', views.adviser_enrollment_requests, name='adviser_enrollment_requests'),
    path('adviser/features/', views.subject_list, name='adviser_features'),  # Redirects to subject_list which shows features for advisers
    path('adviser/subjects-monitor/', views.adviser_subjects_monitor, name='adviser_subjects_monitor'),
    path('adviser/absences/', views.adviser_absent_students, name='adviser_absent_students'),
    path('adviser/absences/mark-present/', views.adviser_mark_absences_present, name='adviser_mark_absences_present'),
    path('adviser/evidence/decline/', views.decline_attendance_evidence, name='decline_attendance_evidence'),
    path('api/enrollment-requests-count/', views.enrollment_requests_count_api, name='enrollment_requests_count_api'),
    
    # API Endpoints for Form Dropdowns
    path('api/courses/', views.api_courses, name='api_courses'),
    path('api/sections/', views.api_sections, name='api_sections'),
    path('api/subjects/', views.api_subjects, name='api_subjects'),
    path('api/advisers/', views.api_advisers, name='api_advisers'),
    path('api/student-subjects/<int:student_id>/', views.api_student_subjects, name='api_student_subjects'),
    path('api/instructors/', views.api_instructors, name='api_instructors'),
    # Calendar views and API
    path('calendar/', views.calendar_events_view, name='calendar_events'),
    path('events/create/', views.events_create_api, name='events_create_api'),
    path('events/list/', views.events_list_api, name='events_list_api'),
    path('events/<int:event_id>/update/', views.events_update_api, name='events_update_api'),
    path('events/<int:event_id>/delete/', views.events_delete_api, name='events_delete_api'),
    path('events/cleanup-holiday-absences/', views.cleanup_holiday_absences, name='cleanup_holiday_absences'),
    path('subject/<int:subject_id>/sections/', views.get_subject_sections_api, name='get_subject_sections_api'),
    
    # Question Answer Statistics
    path('student/answer-statistics/', views.question_answer_statistics, name='question_answer_statistics'),
    
    # API Endpoints
    path('api/folders/', views.get_folders_by_subject_api, name='api_folders_by_subject'),
    path('api/questions/', views.get_questions_by_folder_api, name='api_questions_by_folder'),
    
    # Question Folder Management
    path('folders/', views.folder_list, name='folder_list'),
    path('folders/create/', views.folder_create, name='folder_create'),
    path('folders/<int:pk>/edit/', views.folder_edit, name='folder_edit'),
    path('folders/<int:pk>/delete/', views.folder_delete, name='folder_delete'),
    path('folders/<int:pk>/duplicate/', views.folder_duplicate, name='folder_duplicate'),
    path('folders/<int:pk>/shuffle/', views.folder_shuffle_questions, name='folder_shuffle_questions'),
    path('folders/<int:pk>/download-scores/', views.folder_download_scores_pdf, name='folder_download_scores_pdf'),
    path('folders/<int:pk>/attempts/', views.folder_attempts_api, name='folder_attempts_api'),
    path('folders/<int:pk>/edit-questions/', views.folder_edit_all_questions, name='folder_edit_all_questions'),
    
    # Question Management
    path('questions/', views.question_list, name='question_list'),
    path('questions/setup/', views.question_setup, name='question_setup'),
    path('questions/create/', views.question_create, name='question_create'),
    path('questions/<int:pk>/edit/', views.question_edit, name='question_edit'),
    path('questions/<int:pk>/delete/', views.question_delete, name='question_delete'),
    path('questions/delete-all/', views.delete_all_questions, name='delete_all_questions'),
    path('questions/<int:pk>/scores/', views.question_scores, name='question_scores'),
    path('api/update-default-points/', views.update_default_points, name='update_default_points'),
]