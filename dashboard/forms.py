from django import forms
from stores.models import Product, Merchant, Category, ProductImage
from django.core.exceptions import ValidationError


class ProductForm(forms.ModelForm):
    """
    Form for creating and editing products.
    Validates images and ensures proper data entry.
    """
    # Secondary images fields (up to 4)
    secondary_image_1 = forms.ImageField(required=False, widget=forms.FileInput(attrs={
        'class': 'form-control',
        'accept': 'image/*'
    }))
    secondary_image_2 = forms.ImageField(required=False, widget=forms.FileInput(attrs={
        'class': 'form-control',
        'accept': 'image/*'
    }))
    secondary_image_3 = forms.ImageField(required=False, widget=forms.FileInput(attrs={
        'class': 'form-control',
        'accept': 'image/*'
    }))
    secondary_image_4 = forms.ImageField(required=False, widget=forms.FileInput(attrs={
        'class': 'form-control',
        'accept': 'image/*'
    }))
    
    class Meta:
        model = Product
        fields = ['title', 'description', 'price', 'discount_type', 'discount_value', 'categories', 'image', 'stock_quantity', 'published']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Product name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe your product...'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'discount_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'discount_value': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': '0'
            }),
            'categories': forms.CheckboxSelectMultiple(attrs={
                'class': 'form-check-input'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'stock_quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'published': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        """Filter categories to only show merchant's categories"""
        merchant = kwargs.pop('merchant', None)
        super().__init__(*args, **kwargs)
        
        if merchant:
            self.fields['categories'].queryset = Category.objects.filter(merchant=merchant)
        elif self.instance and self.instance.pk:
            self.fields['categories'].queryset = Category.objects.filter(merchant=self.instance.merchant)
        
        # Make categories required
        self.fields['categories'].required = True
    
    def clean_categories(self):
        """Ensure at least one category is selected"""
        categories = self.cleaned_data.get('categories')
        if not categories or categories.count() == 0:
            raise ValidationError('Product must belong to at least one category.')
        return categories
    
    def clean_image(self):
        """Validate image file size and type"""
        image = self.cleaned_data.get('image')
        if image:
            # Check file size (max 5MB)
            if image.size > 5 * 1024 * 1024:
                raise ValidationError('Image file size must be under 5MB.')
            
            # Check file extension
            valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
            ext = image.name.lower().split('.')[-1]
            if f'.{ext}' not in valid_extensions:
                raise ValidationError('Unsupported image format. Use JPG, PNG, GIF, or WebP.')
        
        return image
    
    def clean_price(self):
        """Ensure price is positive"""
        price = self.cleaned_data.get('price')
        if price and price <= 0:
            raise ValidationError('Price must be greater than zero.')
        return price
    
    def clean_secondary_image(self, field_name):
        """Validate secondary image file"""
        image = self.cleaned_data.get(field_name)
        if image:
            # Check file size (max 5MB)
            if image.size > 5 * 1024 * 1024:
                raise ValidationError(f'{field_name}: Image file size must be under 5MB.')
            
            # Check file extension
            valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
            ext = image.name.lower().split('.')[-1]
            if f'.{ext}' not in valid_extensions:
                raise ValidationError(f'{field_name}: Unsupported image format. Use JPG, PNG, GIF, or WebP.')
        return image
    
    def clean_secondary_image_1(self):
        return self.clean_secondary_image('secondary_image_1')
    
    def clean_secondary_image_2(self):
        return self.clean_secondary_image('secondary_image_2')
    
    def clean_secondary_image_3(self):
        return self.clean_secondary_image('secondary_image_3')
    
    def clean_secondary_image_4(self):
        return self.clean_secondary_image('secondary_image_4')
    
    def save_secondary_images(self, product):
        """Save secondary images after product is saved"""
        for i in range(1, 5):
            field_name = f'secondary_image_{i}'
            image = self.cleaned_data.get(field_name)
            if image:
                ProductImage.objects.create(
                    product=product,
                    image=image,
                    order=i - 1
                )


class MerchantSettingsForm(forms.ModelForm):
    """
    Form for updating merchant store settings.
    """
    class Meta:
        model = Merchant
        fields = ['name', 'description', 'theme', 'logo', 'primary_color']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Store name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Tell customers about your store...'
            }),
            'theme': forms.Select(attrs={
                'class': 'form-select'
            }),
            'logo': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'primary_color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color'
            }),
        }
    
    def clean_logo(self):
        """Validate logo file"""
        logo = self.cleaned_data.get('logo')
        if logo:
            if logo.size > 2 * 1024 * 1024:
                raise ValidationError('Logo file size must be under 2MB.')
        return logo


class CategoryForm(forms.ModelForm):
    """
    Form for creating and editing categories.
    """
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Category name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe this category...'
            }),
        }
    
    def clean_name(self):
        """Ensure category name is not empty"""
        name = self.cleaned_data.get('name')
        if not name or name.strip() == '':
            raise ValidationError('Category name cannot be empty.')
        return name.strip()
