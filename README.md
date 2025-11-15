# Expense Tracker (Streamlit)
A personalized and interactive Expense Tracker built using **Streamlit**, designed to help users record, track, and analyze their daily spending with ease.  
It supports category-based budgets, monthly analytics, charts, and a clean CSV-based data storage,making it lightweight, fast, and easy to use.

## Features
### Add & Manage Expenses
- Add expenses with:
  - Date
  - Category
  - Amount
  - Payment Method  
- Edit records directly using Streamlit's table editor  
- Download filtered expenses as CSV  
- Clear all data with one click  

### Smart Date Handling
- Auto-detects the current month's start & end  
- Supports custom date-range filtering

### Analytics Dashboard
Includes:
- Total expenses  
- This month's expenses  
- Average daily spending  
- Category-wise pie chart  
- Monthly spending trend (auto-fills missing months)

### Budgets
- Set per-category monthly budgets  
- Visual progress bars showing spending vs budget  

### Data Storage
- All expenses saved to `expenses.csv`  
- App settings stored in `settings.json`  
- Auto-handles date formats & dtype consistency

### Tech Stack
- Python
- Streamlit
- Pandas
- Plotly
- JSON / CSV
