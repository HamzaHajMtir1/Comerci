# Django Multi-Tenant E-Commerce Platform

A fully functional, production-ready Django application that allows users to create and manage their own online stores with customizable themes.

## 🌟 Features

### Core Functionality
- **Multi-Tenant Architecture**: Each registered user gets their own isolated store
- **User Management**: Secure authentication with automatic merchant profile creation
- **Product Management**: Full CRUD operations for products with image uploads
- **Theme System**: Two professional, customizable themes (Modern & Classic)
- **Secure Dashboard**: Protected admin panel for each merchant
- **Public Storefronts**: Dynamic sub-sites with unique URLs per merchant

### Key Highlights
- ✅ Django best practices throughout
- ✅ Class-based views for maintainability
- ✅ Automatic slug generation for SEO-friendly URLs
- ✅ Image validation and safe file handling
- ✅ Responsive Bootstrap 5 UI
- ✅ Pagination for product listings
- ✅ User permission enforcement
- ✅ Professional dashboard with statistics
- ✅ Two distinct, customizable themes

## 📁 Project Structure

```
comerci/
├── accounts/              # User authentication & management
│   ├── models.py         # Custom User model
│   ├── views.py          # Login, Register, Logout views
│   ├── forms.py          # Authentication forms
│   └── urls.py           # Auth routes
├── stores/               # Store & Product models
│   ├── models.py         # Merchant & Product models
│   ├── views.py          # Public storefront views
│   ├── signals.py        # Auto-create merchant profiles
│   └── urls.py           # Public store routes
├── dashboard/            # Merchant control panel
│   ├── views.py          # Dashboard CRUD views
│   ├── forms.py          # Product & Settings forms
│   └── urls.py           # Dashboard routes
├── templates/
│   ├── base.html         # Base template
│   ├── accounts/         # Auth templates
│   ├── dashboard/        # Dashboard templates
│   └── stores/
│       ├── home.html     # Platform homepage
│       └── themes/
│           ├── t1/       # Modern theme
│           └── t2/       # Classic theme
├── static/               # CSS, JS, images
├── media/                # User uploads
└── manage.py
```

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- pip
- virtualenv (recommended)

### Installation

1. **Clone or navigate to the project directory**
   ```powershell
   cd c:\Users\hamza\Downloads\comerci
   ```

2. **Create a virtual environment**
   ```powershell
   python -m venv venv
   ```

3. **Activate the virtual environment**
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

4. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

5. **Apply migrations**
   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create a superuser** (optional, for admin access)
   ```powershell
   python manage.py createsuperuser
   ```

7. **Run the development server**
   ```powershell
   python manage.py runserver
   ```

8. **Access the application**
   - Homepage: http://127.0.0.1:8000/
   - Admin Panel: http://127.0.0.1:8000/admin/
   - Register: http://127.0.0.1:8000/accounts/register/

## 📖 Usage Guide

### For Store Owners

1. **Register an Account**
   - Visit `/accounts/register/`
   - Fill in username, email, and password
   - A merchant profile is automatically created

2. **Access Your Dashboard**
   - Login at `/accounts/login/`
   - Navigate to Dashboard (top menu)
   - View statistics and recent products

3. **Add Products**
   - Click "Add Product" in dashboard
   - Fill in title, description, price, stock
   - Upload product image (optional)
   - Choose to publish immediately or save as draft

4. **Customize Your Store**
   - Go to Settings in dashboard
   - Update store name and description
   - Choose between Modern (t1) or Classic (t2) theme
   - Upload store logo
   - Select primary brand color

5. **View Your Store**
   - Click "Preview Store" in dashboard
   - Share your store URL: `/store/<your-slug>/`

### Store URLs

Each merchant gets a unique public URL:
- Storefront: `/store/<merchant-slug>/`
- Product Detail: `/store/<merchant-slug>/<product-slug>/`

## 🎨 Themes

### Theme 1 (Modern)
- Clean, minimalist design
- Grid-based product layout
- Gradient backgrounds
- Focus on product imagery

### Theme 2 (Classic)
- Traditional, elegant styling
- Serif typography (Merriweather)
- Darker color scheme
- Professional business appearance

## 🔒 Security Features

- User authentication required for dashboard access
- Merchant ownership verification on all edit operations
- CSRF protection on all forms
- Image file validation (type and size)
- Isolated data per merchant (no cross-merchant access)
- SQL injection protection via Django ORM
- XSS protection with Django templates

## 🛠️ Technology Stack

- **Backend**: Django 5.2.7
- **Database**: SQLite (development) - easily upgradable to PostgreSQL
- **Frontend**: Bootstrap 5.3, Bootstrap Icons
- **Authentication**: Django Auth System
- **Image Handling**: Django ImageField with Pillow

## 📝 Models

### User (Custom)
- Extends AbstractUser
- Unique email field

### Merchant
- OneToOne with User
- Fields: name, slug, theme, description, logo, primary_color
- Auto-generated unique slugs

### Product
- ForeignKey to Merchant
- Fields: title, slug, description, price, image, stock_quantity, published
- Unique slugs per merchant
- Structured image uploads: `products/%Y/%m/%d/`

## 🎯 Key Features Implemented

✅ **User Management**
- Django authentication system
- Auto-create merchant on registration
- OneToOne User-Merchant relationship
- Protected dashboard routes

✅ **Data Models**
- Clean models with proper constraints
- Unique slug enforcement
- Auto-generation of slugs
- Published flag for products

✅ **Dashboard**
- Statistics overview
- Product CRUD operations
- Image upload functionality
- Theme selection
- Store settings management
- Preview functionality
- Owner-only access control

✅ **Public Storefront**
- Dynamic theme loading
- Published products only
- Pagination (12 items per page)
- Product detail pages
- Related products

✅ **Media Handling**
- Proper Django media configuration
- Structured upload paths
- File size validation (5MB products, 2MB logos)
- File type validation

✅ **Code Quality**
- Django best practices
- Class-based views
- Organized app structure
- Comments and docstrings
- Reusable mixins for security

## 🚀 Production Deployment Notes

Before deploying to production:

1. Update `settings.py`:
   ```python
   DEBUG = False
   ALLOWED_HOSTS = ['yourdomain.com']
   SECRET_KEY = os.environ.get('SECRET_KEY')
   ```

2. Use PostgreSQL instead of SQLite
3. Configure a proper web server (Nginx + Gunicorn)
4. Set up static file serving
5. Use AWS S3 or similar for media files
6. Enable HTTPS
7. Set up proper logging
8. Configure email backend for notifications

## 📄 License

This project is provided as-is for educational and commercial use.

## 👨‍💻 Developer Notes

- All views are protected with `@login_required` or `LoginRequiredMixin`
- `MerchantOwnerMixin` ensures users can only edit their own data
- Signals auto-create merchant profiles on user registration
- Slug generation handles duplicates automatically
- Both themes are fully responsive
- Easy to add new themes by creating new template directories

## 🐛 Troubleshooting

**Issue**: Images not displaying
- Ensure `MEDIA_URL` and `MEDIA_ROOT` are configured in settings
- Verify media URL patterns are added in development mode

**Issue**: Migration errors
- Delete `db.sqlite3` and migrations folders
- Run `makemigrations` and `migrate` again

**Issue**: Static files not loading
- Run `python manage.py collectstatic`
- Ensure `STATIC_ROOT` is configured

## 📞 Support

For issues or questions about the implementation, refer to:
- Django documentation: https://docs.djangoproject.com/
- Bootstrap documentation: https://getbootstrap.com/docs/

---

**Built with ❤️ using Django**
