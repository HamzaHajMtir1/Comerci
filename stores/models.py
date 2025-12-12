from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError
import uuid


class Merchant(models.Model):
    """
    Merchant profile for each user's store.
    Each user has exactly one merchant profile (OneToOne relationship).
    """
    THEME_CHOICES = [
        ('t1', 'Modern Theme'),
        ('t2', 'Classic Theme'),
        ('minimal', 'Minimal & Clean (Apple-inspired)'),
        ('colorful', 'Creative & Colorful (Vibrant)'),
        ('luxury', 'Luxury & Premium (Dark Elegant)'),
    ]
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='merchant'
    )
    name = models.CharField(max_length=200, help_text="Your store name")
    slug = models.SlugField(max_length=200, unique=True, help_text="URL-friendly store name")
    description = models.TextField(blank=True, help_text="Describe your store")
    theme = models.CharField(
        max_length=20,
        choices=THEME_CHOICES,
        default='t1',
        help_text="Choose your store theme"
    )
    logo = models.ImageField(upload_to='logos/', blank=True, null=True)
    primary_color = models.CharField(max_length=7, default='#007bff', help_text="Hex color code")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Merchant'
        verbose_name_plural = 'Merchants'
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        """Auto-generate slug from name if not provided"""
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Merchant.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        """Return the public store URL"""
        return reverse('stores:storefront', kwargs={'merchant_slug': self.slug})


class Category(models.Model):
    """
    Category model for organizing products.
    Each category belongs to a merchant.
    """
    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name='categories'
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        unique_together = [['merchant', 'slug']]
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
    
    def __str__(self):
        return f"{self.name} - {self.merchant.name}"
    
    def save(self, *args, **kwargs):
        """Auto-generate slug from name if not provided"""
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Category.objects.filter(merchant=self.merchant, slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Product(models.Model):
    """
    Product model for items sold in each merchant's store.
    Each product belongs to exactly one merchant.
    """
    DISCOUNT_TYPE_CHOICES = [
        ('none', 'No Discount'),
        ('percentage', 'Percentage Off'),
        ('fixed', 'Fixed Amount Off'),
    ]
    
    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name='products'
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Discount fields (optional)
    discount_type = models.CharField(
        max_length=20,
        choices=DISCOUNT_TYPE_CHOICES,
        default='none',
        help_text="Type of discount to apply"
    )
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Discount amount (percentage or fixed value in TND)"
    )
    
    categories = models.ManyToManyField(
        Category,
        related_name='products',
        help_text="Select at least one category"
    )
    image = models.ImageField(upload_to='products/%Y/%m/%d/', blank=True, null=True)
    published = models.BooleanField(default=True, help_text="Show this product in your store")
    stock_quantity = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = [['merchant', 'slug']]
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        indexes = [
            models.Index(fields=['merchant', 'published']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.merchant.name}"
    
    def save(self, *args, **kwargs):
        """Auto-generate slug from title if not provided"""
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Product.objects.filter(merchant=self.merchant, slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
    
    def clean(self):
        """Validate that product has at least one category"""
        super().clean()
        if self.pk and self.categories.count() == 0:
            raise ValidationError({'categories': 'Product must belong to at least one category.'})
    
    def get_absolute_url(self):
        """Return the product detail URL"""
        return reverse('stores:product_detail', kwargs={
            'merchant_slug': self.merchant.slug,
            'product_slug': self.slug
        })
    
    @property
    def name(self):
        """Alias for title to maintain compatibility with templates"""
        return self.title
    
    @property
    def has_discount(self):
        """Check if product has an active discount"""
        return self.discount_type != 'none' and self.discount_value > 0
    
    @property
    def discount_percentage(self):
        """Get discount percentage for display"""
        if self.discount_type == 'percentage':
            return int(self.discount_value)
        elif self.discount_type == 'fixed' and self.price > 0:
            return int((self.discount_value / self.price) * 100)
        return 0
    
    @property
    def discounted_price(self):
        """Calculate the price after discount"""
        if not self.has_discount:
            return self.price
        
        if self.discount_type == 'percentage':
            discount_amount = (self.price * self.discount_value) / 100
            return max(self.price - discount_amount, 0)
        elif self.discount_type == 'fixed':
            return max(self.price - self.discount_value, 0)
        
        return self.price
    
    @property
    def original_price(self):
        """Return the original price (before discount)"""
        return self.price
    
    @property
    def final_price(self):
        """Return the final price (after any discount)"""
        return self.discounted_price


class Order(models.Model):
    """
    Order model for tracking customer purchases.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    
    PAYMENT_CHOICES = [
        ('cod', 'Cash on Delivery'),
        ('card', 'Credit/Debit Card'),
        ('paypal', 'PayPal'),
    ]
    
    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name='orders'
    )
    order_number = models.CharField(max_length=100, unique=True, editable=False)
    
    # Customer Information
    customer_name = models.CharField(max_length=200)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=20)
    
    # Delivery Address
    address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    
    # Order Details
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Pricing
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    tva_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="TVA 19%")
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Payment
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='cod')
    is_paid = models.BooleanField(default=False)
    
    # Admin tracking
    seen = models.BooleanField(default=False, help_text="Whether admin has viewed this order")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
        indexes = [
            models.Index(fields=['merchant', 'status']),
            models.Index(fields=['order_number']),
        ]
    
    def __str__(self):
        return f"Order {self.order_number} - {self.customer_name}"
    
    def save(self, *args, **kwargs):
        """Auto-generate order number if not provided"""
        if not self.order_number:
            timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
            unique_id = str(uuid.uuid4())[:8]
            self.order_number = f"ORD-{timestamp}-{unique_id}"
        super().save(*args, **kwargs)
    
    def calculate_total(self):
        """Calculate order total from items"""
        self.subtotal = sum(item.get_total() for item in self.items.all())
        self.total = self.subtotal + self.delivery_fee
        return self.total


class OrderItem(models.Model):
    """
    Individual items within an order.
    """
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        related_name='order_items'
    )
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Price at time of order
    
    class Meta:
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'
    
    def __str__(self):
        return f"{self.quantity}x {self.product.name if self.product else 'Deleted Product'}"
    
    def get_total(self):
        """Calculate total price for this item"""
        return self.quantity * self.price


class ProductImage(models.Model):
    """
    Secondary images for products.
    Each product can have up to 4 secondary images.
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='secondary_images'
    )
    image = models.ImageField(upload_to='products/secondary/%Y/%m/%d/')
    order = models.PositiveIntegerField(default=0, help_text="Display order (0-3)")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'created_at']
        verbose_name = 'Product Image'
        verbose_name_plural = 'Product Images'
    
    def __str__(self):
        return f"Image {self.order + 1} for {self.product.title}"
    
    def clean(self):
        """Validate that product doesn't have more than 4 secondary images"""
        super().clean()
        if self.product_id:
            existing_count = ProductImage.objects.filter(product=self.product).exclude(pk=self.pk).count()
            if existing_count >= 4:
                raise ValidationError('A product can have at most 4 secondary images.')
