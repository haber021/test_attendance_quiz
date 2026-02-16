# 📝 Enhanced Question Creator - User Guide

## Overview
The new Google Forms-style question creation interface makes adding questions faster, easier, and more intuitive.

## ✨ Features

### 🎯 Clean, Modern Interface
- **Google Forms-inspired design** - Familiar and easy to use
- **Inline editing** - No page reloads needed
- **Drag-and-drop ready** - Organized question cards
- **Responsive** - Works on desktop, tablet, and mobile

### 🚀 Quick Question Creation

1. **Question Type Selection**
   - Click the type selector dropdown
   - Choose from: Multiple Choice, True/False, Calculation
   - Icon changes to match your selection

2. **Add Question Text**
   - Simply click and type your question
   - Auto-expanding text area
   - No character limits

3. **Difficulty Level**
   - Three levels: Easy, Medium, Hard
   - Color-coded buttons for quick selection
   - Medium selected by default

4. **Answer Options**
   - Start with 2 options (A & B)
   - Click "Add option" for C and D
   - Remove options by clicking the X icon
   - Mark correct answer by clicking the radio button

5. **Optional Features**
   - **Image Upload**: Click the image icon to add visuals
   - **Explanation**: Click lightbulb icon to add answer explanations
   - **Required Toggle**: Enable/disable question requirement

### 🔄 Advanced Features

#### Duplicate Questions
- Click the copy icon to duplicate a question
- All settings are copied (type, difficulty, options)
- Edit the duplicate for similar questions

#### Delete Questions
- Click the trash icon to remove a question
- Cannot delete if only one question remains

#### Batch Save
- Create multiple questions in one session
- Click "Save All Questions" when ready
- All questions saved simultaneously

## 🎨 How to Use

### Step 1: Select Subject & Folder
1. Go to Question Setup page
2. Select your subject (e.g., CIS204B)
3. Optionally select a folder (e.g., Quiz 1)
4. Click "Continue to Add Questions"

### Step 2: Create Questions
1. **First Question Card appears automatically**
2. Fill in:
   - Question text
   - Select question type
   - Choose difficulty
   - Enter answer options (minimum 2)
   - Mark correct answer
   - Add explanation (optional)

3. **Add More Questions**
   - Click "Add Question" button
   - New card appears
   - Repeat the process

4. **Save Your Work**
   - Click "Save All Questions" (bottom right)
   - Success notification appears
   - Redirects to question list

## 💡 Tips for Best Results

### Question Writing
- ✅ Keep questions clear and concise
- ✅ Make all options plausible
- ✅ Use parallel structure for options
- ✅ Add explanations to enhance learning

### Interface Tips
- **Click the radio button** next to an option to mark it as correct
- **Use keyboard Tab** to move between fields quickly
- **Click question card** to focus and highlight it
- **Add explanations** for better student learning

### Efficiency Tricks
1. **Duplicate similar questions** - Save time on related topics
2. **Add all questions at once** - No need to save individually
3. **Use option C & D strategically** - Only when needed
4. **Set difficulty appropriately** - Helps with question banks

## 🔧 Technical Details

### Supported Question Types
- **Multiple Choice**: 2-4 answer options
- **True/False**: Built-in with A/B options
- **Calculation**: For math/number problems
- **Concept**: Understanding-based questions
- **Application**: Real-world application

### Difficulty Levels
- **Easy** (Green): Basic recall and understanding
- **Medium** (Blue): Application and analysis
- **Hard** (Red): Synthesis and evaluation

### Validation Rules
- ✅ Question text is required
- ✅ Minimum 2 options required (A & B)
- ✅ One correct answer must be selected
- ✅ All option fields must be filled if visible

## 🆚 Enhanced vs. Classic Interface

### When to Use Enhanced (Default)
- Creating multiple questions quickly
- Need visual, intuitive interface
- Working on mobile/tablet
- Prefer modern design

### When to Use Classic
- Need advanced form features
- Prefer traditional Django forms
- Have specific workflow requirements
- Add `?enhanced=false` to URL

## 🔗 Access the Interface

### Default (Enhanced)
```
/questions/create/
```

### Classic Interface
```
/questions/create/?enhanced=false
```

## 📱 Mobile Support

The enhanced interface is fully responsive:
- Touch-friendly buttons and inputs
- Optimized layout for smaller screens
- Swipe gestures supported
- Full functionality preserved

## 🎯 Common Workflows

### Quick Quiz Creation
1. Select subject → folder
2. Add 10 questions using "Add Question"
3. Duplicate similar questions
4. Save all at once

### Mixed Difficulty Bank
1. Create Easy questions first
2. Click difficulty buttons to change
3. Add Medium and Hard questions
4. Save complete bank

### With Explanations
1. Create question normally
2. Click lightbulb icon
3. Add detailed explanation
4. Helps students learn from mistakes

## ✅ Success Indicators

- **Green toast notification**: Questions saved successfully
- **Border highlight**: Active question card
- **Checkmark on radio**: Correct answer marked
- **Blue border on difficulty**: Selected level

## 🐛 Troubleshooting

### Question won't save
- Check all required fields are filled
- Ensure at least 2 options are provided
- Verify correct answer is selected

### Can't add more options
- Maximum 4 options (A, B, C, D)
- Remove existing option first

### Changes not saving
- Click "Save All Questions" button
- Check network connection
- Verify you're logged in

## 🚀 Future Enhancements

Coming soon:
- Image upload for questions
- Rich text editor
- Question preview
- Bulk import from CSV
- Question templates
- Randomize options

## 📞 Support

If you encounter issues:
1. Check this guide first
2. Try refreshing the page
3. Use classic interface as backup
4. Contact system administrator

---

**Last Updated**: February 2026  
**Version**: 1.0  
**Compatible With**: System-Flow Advanced Test Platform
