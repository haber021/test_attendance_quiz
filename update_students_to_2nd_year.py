"""
Script to update all students to 2nd year
"""
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from attendance.models import Student

def update_students_to_2nd_year():
    """Update all students to 2nd year"""
    students = Student.objects.all()
    total_students = students.count()
    
    if total_students == 0:
        print("No students found in the database.")
        return
    
    print(f"Found {total_students} student(s)")
    print("Updating all students to 2nd year...")
    
    # Update all students to year '2' (2nd Year)
    updated_count = students.update(year='2')
    
    print(f"✓ Successfully updated {updated_count} student(s) to 2nd Year")
    
    # Show some examples
    print("\nExample students after update:")
    for student in students[:5]:
        print(f"  - {student.name}: {student.get_year_display()}")

if __name__ == '__main__':
    update_students_to_2nd_year()
