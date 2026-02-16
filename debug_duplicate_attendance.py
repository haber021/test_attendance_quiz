"""
Debug script to find the actual duplicate Attendance records causing the error.
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Attendance
from datetime import date

def find_actual_duplicates():
    """Find records that would cause update_or_create to fail"""
    
    today = date.today()
    
    print(f"Looking for duplicate Attendance records for today ({today})...")
    
    # Get all attendance records for today
    today_records = Attendance.objects.filter(date=today)
    
    print(f"Total Attendance records for today: {today_records.count()}")
    
    # Group by student and subject (the way update_or_create is querying)
    from collections import defaultdict
    groupings = defaultdict(list)
    
    for record in today_records:
        key = (record.student_id, record.subject_id, record.date)
        groupings[key].append(record)
    
    # Find groups with more than one record
    duplicates_found = 0
    for key, records in groupings.items():
        if len(records) > 1:
            student_id, subject_id, date_val = key
            print(f"\n{'='*80}")
            print(f"DUPLICATE FOUND: Student ID {student_id}, Subject ID {subject_id}, Date {date_val}")
            print(f"Found {len(records)} records:")
            for i, rec in enumerate(records, 1):
                print(f"  [{i}] ID: {rec.id}, Status: {rec.status}, Time In: {rec.time_in}, "
                      f"Schedule: {rec.schedule_id}, Created: {rec.created_at}")
            
            duplicates_found += 1
            
            # Show which record would be kept if we delete duplicates
            if records:
                sorted_records = sorted(records, key=lambda x: (x.created_at or date.min, x.id), reverse=True)
                print(f"  >> WOULD KEEP: ID {sorted_records[0].id} (most recent)")
                print(f"  >> WOULD DELETE: {[r.id for r in sorted_records[1:]]}")
    
    if duplicates_found == 0:
        print("\nNo duplicates found for today using (student, subject, date) grouping.")
        print("Checking all dates...")
        
        # Check all dates
        all_records = Attendance.objects.all()
        groupings_all = defaultdict(list)
        
        for record in all_records:
            key = (record.student_id, record.subject_id, record.date)
            groupings_all[key].append(record)
        
        for key, records in groupings_all.items():
            if len(records) > 1:
                student_id, subject_id, date_val = key
                print(f"\n{'='*80}")
                print(f"DUPLICATE FOUND: Student ID {student_id}, Subject ID {subject_id}, Date {date_val}")
                print(f"Found {len(records)} records:")
                for i, rec in enumerate(records, 1):
                    print(f"  [{i}] ID: {rec.id}, Status: {rec.status}, Time In: {rec.time_in}, "
                          f"Schedule: {rec.schedule_id}, Created: {rec.created_at}")
                
                duplicates_found += 1
    
    print(f"\n{'='*80}")
    print(f"Total duplicate groups found: {duplicates_found}")
    
    return duplicates_found

if __name__ == '__main__':
    find_actual_duplicates()
