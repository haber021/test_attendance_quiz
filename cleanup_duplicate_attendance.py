"""
Script to clean up duplicate Attendance records.
This will keep only one record per (student, subject, date) combination when schedule is NULL,
and one record per (student, subject, date, schedule) when schedule is set.
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Attendance
from django.db.models import Count
from collections import defaultdict

def cleanup_duplicate_attendance():
    """Remove duplicate Attendance records"""
    
    print("Searching for duplicate Attendance records...")
    
    # Find duplicates where schedule is NULL
    null_schedule_groups = (
        Attendance.objects
        .filter(schedule__isnull=True)
        .values('student', 'subject', 'date')
        .annotate(count=Count('id'))
        .filter(count__gt=1)
    )
    
    deleted_null_schedule = 0
    for group in null_schedule_groups:
        # Get all duplicate records for this combination
        duplicates = Attendance.objects.filter(
            student_id=group['student'],
            subject_id=group['subject'],
            date=group['date'],
            schedule__isnull=True
        ).order_by('-created_at', '-id')
        
        count = duplicates.count()
        # Keep the first one (most recent), delete the rest
        if count > 1:
            keep = duplicates.first()
            to_delete = duplicates.exclude(id=keep.id)
            delete_count = to_delete.count()
            
            print(f"Deleting {delete_count} duplicate(s) for Student ID {group['student']}, "
                  f"Subject ID {group['subject']}, Date {group['date']} (NULL schedule)")
            print(f"  Keeping: ID {keep.id}, Status: {keep.status}, Time In: {keep.time_in}")
            
            for dup in to_delete:
                print(f"  Deleting: ID {dup.id}, Status: {dup.status}, Time In: {dup.time_in}")
            
            to_delete.delete()
            deleted_null_schedule += delete_count
    
    # Find duplicates where schedule is NOT NULL
    scheduled_groups = (
        Attendance.objects
        .filter(schedule__isnull=False)
        .values('student', 'subject', 'date', 'schedule')
        .annotate(count=Count('id'))
        .filter(count__gt=1)
    )
    
    deleted_scheduled = 0
    for group in scheduled_groups:
        # Get all duplicate records for this combination
        duplicates = Attendance.objects.filter(
            student_id=group['student'],
            subject_id=group['subject'],
            date=group['date'],
            schedule_id=group['schedule']
        ).order_by('-created_at', '-id')
        
        count = duplicates.count()
        # Keep the first one (most recent), delete the rest
        if count > 1:
            keep = duplicates.first()
            to_delete = duplicates.exclude(id=keep.id)
            delete_count = to_delete.count()
            
            print(f"Deleting {delete_count} duplicate(s) for Student ID {group['student']}, "
                  f"Subject ID {group['subject']}, Date {group['date']}, Schedule ID {group['schedule']}")
            print(f"  Keeping: ID {keep.id}, Status: {keep.status}, Time In: {keep.time_in}")
            
            for dup in to_delete:
                print(f"  Deleting: ID {dup.id}, Status: {dup.status}, Time In: {dup.time_in}")
            
            to_delete.delete()
            deleted_scheduled += delete_count
    
    total_deleted = deleted_null_schedule + deleted_scheduled
    print(f"\nCleanup complete!")
    print(f"Total duplicates deleted: {total_deleted}")
    print(f"  - NULL schedule duplicates: {deleted_null_schedule}")
    print(f"  - Scheduled duplicates: {deleted_scheduled}")
    
    return total_deleted

if __name__ == '__main__':
    deleted_count = cleanup_duplicate_attendance()
    print(f"\nDone! Removed {deleted_count} duplicate Attendance record(s).")
