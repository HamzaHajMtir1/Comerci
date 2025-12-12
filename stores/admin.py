from django.contrib import admin
from .models import Merchant, Product, Category, Order, OrderItem


@admin.register(Merchant)
class MerchantAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'slug', 'theme', 'created_at']
    list_filter = ['theme', 'created_at']
    search_fields = ['name', 'user__username', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'merchant', 'slug', 'created_at']
    list_filter = ['merchant', 'created_at']
    search_fields = ['name', 'description', 'merchant__name']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['merchant', 'name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['title', 'merchant', 'price', 'stock_quantity', 'published', 'created_at']
    list_filter = ['published', 'merchant', 'categories', 'created_at']
    search_fields = ['title', 'description', 'merchant__name']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    list_editable = ['published', 'price', 'stock_quantity']
    filter_horizontal = ['categories']
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Validate categories after saving
        if obj.categories.count() == 0:
            from django.contrib import messages
            messages.error(request, 'Product must have at least one category.')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product', 'quantity', 'price']
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'merchant', 'customer_name', 'status', 'total', 'created_at']
    list_filter = ['status', 'merchant', 'created_at']
    search_fields = ['order_number', 'customer_name', 'customer_email', 'customer_phone']
    readonly_fields = ['order_number', 'created_at', 'updated_at']
    inlines = [OrderItemInline]
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'merchant', 'status')
        }),
        ('Customer Details', {
            'fields': ('customer_name', 'customer_email', 'customer_phone')
        }),
        ('Delivery Address', {
            'fields': ('address', 'city', 'postal_code')
        }),
        ('Order Details', {
            'fields': ('notes', 'subtotal', 'delivery_fee', 'total')
        }),
        ('Payment', {
            'fields': ('payment_method', 'is_paid')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
