# Smart Sales - Connection Troubleshooting Guide

## Quick Fix for "Failed to connect to server" Error

### 1. Start Backend Server
```bash
cd backend
python manage.py runserver 8000
```

### 2. Start Frontend Server
```bash
cd frontend
npm start
```

### 3. Use the Service Starter Script
```bash
python start_services.py
```

## Common Issues and Solutions

### Issue: "Failed to connect to server. Make sure Django backend is running on port 8000"

**Root Cause**: Django backend server is not running or has stopped.

**Solution**:
1. Check if backend is running: `http://127.0.0.1:8000/`
2. If not running, start it: `cd backend && python manage.py runserver 8000`
3. Verify it starts without errors

### Issue: CORS Errors in Browser Console

**Root Cause**: Frontend running on different port than expected.

**Solution**:
1. Check frontend port (usually 3002): `http://localhost:3002/`
2. Verify CORS settings in `backend/backend/settings.py`
3. Ensure `http://localhost:3002` is in `CORS_ALLOWED_ORIGINS`

### Issue: Database Connection Errors

**Root Cause**: PostgreSQL database not accessible.

**Solution**:
1. Check if PostgreSQL is running in Docker
2. Verify database credentials in `backend/backend/settings.py`
3. Test connection: `cd backend && python manage.py dbshell`

### Issue: Authentication Errors

**Root Cause**: JWT tokens expired or invalid.

**Solution**:
1. Clear browser localStorage
2. Try logging in again
3. Check if admin user exists: `cd backend && python manage.py createsuperuser`

## Service URLs

- **Frontend**: http://localhost:3002/
- **Backend API**: http://127.0.0.1:8000/
- **Admin Panel**: http://127.0.0.1:8000/admin/

## Health Check Commands

### Backend Health Check
```bash
curl http://127.0.0.1:8000/
```
Should return: `{"message": "Welcome to Smart Sales API", ...}`

### Frontend Health Check
```bash
curl http://localhost:3002/
```
Should return HTML content

### Database Health Check
```bash
cd backend
python manage.py check --database default
```

## Log Locations

### Django Server Logs
- Displayed in terminal where `python manage.py runserver` is running
- Look for HTTP status codes (200 = OK, 500 = Server Error)

### React Development Logs
- Displayed in terminal where `npm start` is running
- Browser console (F12 → Console tab)

### Browser Network Tab
- F12 → Network tab
- Shows all API requests and their status codes
- Red entries indicate failed requests

## Emergency Reset

If all else fails:

1. **Stop all services**:
   - Ctrl+C in backend terminal
   - Ctrl+C in frontend terminal

2. **Restart backend**:
   ```bash
   cd backend
   python manage.py migrate
   python manage.py runserver 8000
   ```

3. **Restart frontend**:
   ```bash
   cd frontend
   npm start
   ```

4. **Clear browser cache**:
   - Ctrl+Shift+R (hard refresh)
   - Clear localStorage in browser dev tools

## Contact Information

If issues persist, check:
1. Django server terminal for error messages
2. Browser console for JavaScript errors
3. Network tab for failed API requests

The most common issue is simply that the Django backend server has stopped running.
Always check this first!
