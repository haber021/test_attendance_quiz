# Question Pagination Configuration Guide

## Overview
Admins can now configure the number of questions displayed per page in the admin panel at `http://127.0.0.1:8000/admin/attendance/question/`.

## How to Configure

### Step 1: Access System Settings
1. Log in to the Django admin panel
2. Navigate to **System Settings** at `http://127.0.0.1:8000/admin/attendance/systemsettings/`
3. Click on the settings entry to edit

### Step 2: Configure Questions Per Page
1. Scroll to the **Admin Panel Settings** section
2. Find the field **Questions per page**
3. Enter your desired number (Range: 10-500)
   - Default: 50 questions per page
   - Minimum: 10 questions per page
   - Maximum: 500 questions per page
4. Click **Save**

### Step 3: View Results
1. Navigate to `http://127.0.0.1:8000/admin/attendance/question/`
2. The question list will now display the number of items you configured
3. Use the pagination controls at the bottom to navigate between pages

## Benefits
- **Faster Loading**: Lower numbers (10-25) for faster page loads
- **More Context**: Higher numbers (100-200) to see more questions at once
- **Customizable**: Adjust based on your preference and system performance

## Technical Details
- **Model Field**: `SystemSettings.questions_per_page`
- **Implementation**: Uses Django's `get_list_per_page()` method in `QuestionAdmin`
- **Database Migration**: `0050_add_questions_per_page_setting.py`

## Example Values
- **10-25**: Best for slower connections or large question databases
- **50**: Default, balanced performance
- **100-200**: Good for reviewing many questions quickly
- **300-500**: Maximum context, may be slower on large datasets
