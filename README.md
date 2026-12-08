# Smart Sales Management System

A comprehensive sales, inventory, and analytics platform designed to streamline business operations. This project consists of a Django-based REST API backend and a React-based frontend application.

## Project Overview

Smart Sales is a full-stack web application built to help businesses manage their sales processes, track inventory levels, and gain insights through advanced analytics and forecasting tools. It features a robust role-based access control system, ensuring that sensitive data and management functions are only accessible to authorized personnel.

## Core Features

### Sales and Order Management
- Create and manage sales transactions.
- Track customer information and purchase history.
- Automatic VAT (Value Added Tax) calculation (standard 15% rate).
- Support for multiple payment methods.

### Inventory Tracking
- Real-time stock level monitoring.
- Automated low-stock alerts and notifications.
- Category-based product organization.
- Detailed product information including cost and selling price tracking for profit analysis.

### Analytics and Reporting
- Sales performance dashboards.
- Product performance tracking.
- Financial reporting covering revenue and expenses.
- Sales representative performance metrics.
- Export options for reports.

### Sales Forecasting
- Advanced forecasting using ARIMA, Exponential Smoothing, and Moving Average models.
- Predicted revenue and quantity insights based on historical data.
- Confidence intervals and accuracy metrics for predictions.

### User Management and Security
- Secure authentication using JWT (JSON Web Tokens).
- Role-based access control (Admin, Manager, Salesperson).
- Password reset functionality via email.
- Real-time notifications for system events (new sales, registration, low stock).

### Expense Management
- Categorized expense tracking (Rent, Salaries, Marketing, etc.).
- Vendor and receipt management.
- Impact analysis of expenses on overall profitability.

## Technology Stack

### Backend
- Framework: Django
- API: Django REST Framework (DRF)
- Authentication: SimpleJWT
- Database: PostgreSQL (configured for production) / SQLite (for development)
- Data Analysis: Pandas, NumPy, Statsmodels (for forecasting)

### Frontend
- Library: React
- Styling: Vanilla CSS
- Routing: React Router
- Charts: Chart.js, Recharts, Lucide React
- API Communication: Axios

## Installation and Setup

### Prerequisites
- Python 3.10+
- Node.js and npm
- Git

### Backend Setup
1. Navigate to the backend directory:
   cd backend
2. Create and activate a virtual environment:
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
3. Install dependencies:
   pip install -r requirements.txt
4. Configure environment variables:
   Create a .env file in the backend directory based on the provided settings.
5. Run migrations:
   python manage.py migrate
6. Start the development server:
   python manage.py runserver

### Frontend Setup
1. Navigate to the frontend directory:
   cd frontend
2. Install dependencies:
   npm install
3. Start the development server:
   npm start

## Usage

Once both servers are running, access the frontend application at http://localhost:3000 (standard React port). The backend API documentation and admin panel can be accessed at http://127.0.0.1:8000/admin/.

## License

This project is proprietary and intended for internal use.
