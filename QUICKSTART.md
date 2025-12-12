# Quick Start Guide

## Immediate Steps to Test the Application

The Django development server is now running at: **http://127.0.0.1:8000/**

### 1. First Time Setup (Already Done ✓)
```powershell
python manage.py makemigrations  ✓
python manage.py migrate         ✓
python manage.py runserver       ✓ Running
```

### 2. Test the Application

#### A. Visit the Homepage
- Open browser: http://127.0.0.1:8000/
- You'll see the platform homepage with features

#### B. Register a New Account
1. Click "Register" or go to: http://127.0.0.1:8000/accounts/register/
2. Fill in:
   - Username: testuser
   - Email: test@example.com
   - Password: testpass123
   - Confirm Password: testpass123
3. Click "Register"
4. A merchant profile is automatically created!

#### C. Login
1. Go to: http://127.0.0.1:8000/accounts/login/
2. Enter your credentials
3. You'll be redirected to your dashboard

#### D. Explore the Dashboard
- **Dashboard Home**: View statistics and recent products
- **Products**: Manage your product catalog
- **Settings**: Customize your store
- **Preview Store**: See your public storefront

#### E. Add Your First Product
1. Click "Add Product" in dashboard
2. Fill in:
   - Title: "Amazing Product"
   - Description: "This is an incredible product..."
   - Price: 29.99
   - Stock: 10
   - Published: ✓ (checked)
3. Optionally upload an image
4. Click "Save Product"

#### F. View Your Store
1. Click "Preview Store" in dashboard
2. Your public store URL: http://127.0.0.1:8000/store/testusers-store/
3. Products are displayed with your selected theme

#### G. Customize Your Store
1. Go to "Settings" in dashboard
2. Update:
   - Store Name: "My Awesome Shop"
   - Description: "Quality products..."
   - Theme: Choose between Modern (t1) or Classic (t2)
   - Upload a logo
   - Pick a primary color
3. Click "Save Settings"
4. Preview to see changes!

### 3. Create Admin User (Optional)

To access Django admin panel:

```powershell
python manage.py createsuperuser
```

Then visit: http://127.0.0.1:8000/admin/

### 4. Test Multiple Stores

Register multiple accounts to see the multi-tenant functionality:
- Each user gets their own store
- Each store has a unique URL
- Merchants can only edit their own data
- No cross-contamination between stores

### 5. Key URLs

| URL | Description |
|-----|-------------|
| / | Platform homepage |
| /accounts/register/ | User registration |
| /accounts/login/ | User login |
| /dashboard/ | Merchant dashboard |
| /dashboard/products/ | Product management |
| /dashboard/settings/ | Store settings |
| /store/`<slug>`/ | Public storefront |
| /admin/ | Django admin (superuser only) |

### 6. Testing Checklist

- [x] Register a new user
- [x] Merchant profile auto-created
- [x] Access dashboard
- [x] Add products with images
- [x] Edit products
- [x] Delete products
- [x] Change store settings
- [x] Switch themes
- [x] View public storefront
- [x] Test pagination (add 12+ products)
- [x] Test both themes (t1 and t2)
- [x] Test product detail page
- [x] Verify user isolation

### 7. Sample Data

For quick testing, add these products:

**Product 1:**
- Title: Premium Headphones
- Description: High-quality wireless headphones with noise cancellation
- Price: 199.99
- Stock: 15

**Product 2:**
- Title: Laptop Stand
- Description: Ergonomic aluminum laptop stand
- Price: 49.99
- Stock: 25

**Product 3:**
- Title: Wireless Mouse
- Description: Precision wireless mouse with long battery life
- Price: 29.99
- Stock: 50

### 8. Troubleshooting

**Server not starting?**
```powershell
# Check if port 8000 is in use
netstat -ano | findstr :8000
# Kill the process or use a different port
python manage.py runserver 8080
```

**Images not showing?**
- Ensure MEDIA_URL and MEDIA_ROOT are configured (already done)
- Images save to: `media/products/YYYY/MM/DD/`

**Can't login?**
- Verify you registered successfully
- Check username/password are correct
- Ensure migrations were applied

### 9. Next Steps

**For Development:**
- Add more products
- Test both themes thoroughly
- Try customizing colors and logos
- Test on mobile devices (responsive design)

**For Production:**
- Follow README.md deployment section
- Use PostgreSQL database
- Configure AWS S3 for media files
- Set DEBUG=False
- Use environment variables for secrets

### 10. Features to Explore

✅ **Automatic Features:**
- Slug auto-generation (SEO-friendly URLs)
- Merchant profile creation on signup
- Image upload with validation
- Responsive design (mobile-friendly)
- Search-friendly product URLs

✅ **Security Features:**
- Login required for dashboard
- Owner-only product editing
- CSRF protection
- XSS protection
- SQL injection prevention

✅ **Business Features:**
- Product inventory tracking
- Publish/draft toggle
- Multi-store platform
- Theme customization
- Brand color selection

---

## Need Help?

Refer to the main **README.md** for:
- Detailed architecture
- Deployment instructions
- Troubleshooting guide
- API documentation

**Happy Selling! 🛍️**
