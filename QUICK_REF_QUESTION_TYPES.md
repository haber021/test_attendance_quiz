# 📝 Quick Reference: Question Types

## 5 Question Types Available

### 1. ⭕ Multiple Choice
- **What:** Single correct answer from 2-4 options
- **When:** Standard quiz questions
- **Fields:** question_text, option_a-d, correct_answer
- **Example:** "What is 2+2?" → A:3, B:4✓, C:5, D:6

### 2. ☑️ Checkboxes  
- **What:** Multiple correct answers from 2-4 options
- **When:** "Select all that apply" questions
- **Fields:** question_text, option_a-d, checkbox_answers
- **Example:** "Select programming languages" → ✓Python, ✓Java, HTML, ✓C++

### 3. 🔽 Dropdown
- **What:** Single selection from dropdown menu
- **When:** Compact single-choice questions
- **Fields:** question_text, option_a-d, correct_answer
- **Example:** "Choose data type:" → String✓, Number, Boolean, Array

### 4. 📝 Short Answer
- **What:** Brief text response
- **When:** Definitions, names, simple facts
- **Fields:** question_text, answer_text, case_sensitive
- **Example:** "Capital of France?" → "Paris"

### 5. 📄 Paragraph
- **What:** Long-form text response
- **When:** Essays, explanations, analysis
- **Fields:** question_text, answer_text, case_sensitive
- **Example:** "Explain MVC..." → [detailed answer]

---

## Quick Selection Guide

| If you need... | Use this type |
|----------------|---------------|
| One right answer with options | Multiple Choice |
| Multiple right answers | Checkboxes |
| Clean single selection | Dropdown |
| One-word/phrase answer | Short Answer |
| Detailed written response | Paragraph |

---

## Field Reference

### All Types Have:
- `question_text` - The question
- `question_type` - Type identifier
- `difficulty` - easy/medium/hard
- `explanation` - Optional explanation
- `is_active` - Enable/disable

### Type-Specific Fields:

**Choice-based (Multiple Choice, Checkboxes, Dropdown):**
- `option_a`, `option_b`, `option_c`, `option_d`

**Single Answer (Multiple Choice, Dropdown):**
- `correct_answer` - Letter (A/B/C/D)

**Multiple Answer (Checkboxes):**
- `checkbox_answers` - "A,C,D" format

**Text-based (Short Answer, Paragraph):**
- `answer_text` - Expected answer
- `case_sensitive` - true/false

---

## Creation Steps

### For Choice Questions:
1. Select type from dropdown
2. Enter question text
3. Add 2-4 options
4. Mark correct answer(s)
5. Save

### For Text Questions:
1. Select Short Answer or Paragraph
2. Enter question text  
3. Enter expected answer
4. Check case-sensitive if needed
5. Save

---

## Validation Rules

✅ **Required:**
- Question text
- At least 2 options (for choice types)
- Expected answer (for text types)
- At least one correct answer

❌ **Invalid:**
- Empty question
- Less than 2 options
- No correct answer marked
- Empty expected answer

---

## API Data Examples

### Multiple Choice:
```json
{
  "question_type": "multiple_choice",
  "option_a": "Red",
  "option_b": "Blue",
  "correct_answer": "B"
}
```

### Checkboxes:
```json
{
  "question_type": "checkboxes",
  "option_a": "Python",
  "option_b": "HTML",
  "option_c": "Java",
  "checkbox_answers": "A,C"
}
```

### Short Answer:
```json
{
  "question_type": "short_answer",
  "answer_text": "Paris",
  "case_sensitive": false
}
```

---

## Tips

💡 **Multiple Choice:** Use for most standard questions
💡 **Checkboxes:** Clearly state "select all" in question
💡 **Dropdown:** Good for matching questions
💡 **Short Answer:** Keep expected answers simple
💡 **Paragraph:** Provide model answer for grading

---

## Common Use Cases

### Multiple Choice:
- Math problems with one answer
- Historical facts
- Definition selection

### Checkboxes:
- Select valid statements
- Choose applicable items
- Identify multiple characteristics

### Dropdown:
- Match term to definition
- Select category
- Choose data type

### Short Answer:
- Fill in the blank
- Name/term identification
- Simple calculations

### Paragraph:
- Explain a concept
- Compare and contrast
- Analyze a scenario

---

**Need Help?** See [NEW_QUESTION_TYPES_FEATURE.md](NEW_QUESTION_TYPES_FEATURE.md) for full documentation
