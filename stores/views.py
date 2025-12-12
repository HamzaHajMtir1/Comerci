from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.contrib import messages
from datetime import timedelta
import json
from decimal import Decimal
from .models import Merchant, Product, Order, OrderItem


class StorefrontView(ListView):
    """
    Public storefront view for each merchant.
    Displays published products with the selected theme.
    Supports search by name, description, and category.
    """
    model = Product
    context_object_name = 'products'
    paginate_by = 12
    
    def get_queryset(self):
        """Get published products for this merchant, with optional search filtering"""
        self.merchant = get_object_or_404(Merchant, slug=self.kwargs['merchant_slug'])
        queryset = Product.objects.filter(
            merchant=self.merchant,
            published=True
        )
        
        # Handle search query
        self.search_query = self.request.GET.get('search', '').strip()
        if self.search_query:
            queryset = queryset.filter(
                Q(title__icontains=self.search_query) |
                Q(description__icontains=self.search_query) |
                Q(categories__name__icontains=self.search_query)
            ).distinct()
        
        return queryset.order_by('-created_at')
    
    def get_template_names(self):
        """Dynamically select template based on merchant's theme choice"""
        theme = self.merchant.theme
        return [f'stores/themes/{theme}/storefront.html']
    
    def get_context_data(self, **kwargs):
        """Add merchant and search query to context"""
        context = super().get_context_data(**kwargs)
        context['merchant'] = self.merchant
        context['search_query'] = self.search_query
        return context


class ProductDetailView(DetailView):
    """
    Product detail page with theme support.
    """
    model = Product
    context_object_name = 'product'
    
    def get_object(self):
        """Get product by merchant slug and product slug"""
        merchant = get_object_or_404(Merchant, slug=self.kwargs['merchant_slug'])
        return get_object_or_404(
            Product,
            merchant=merchant,
            slug=self.kwargs['product_slug'],
            published=True
        )
    
    def get_template_names(self):
        """Use the merchant's selected theme"""
        merchant = self.object.merchant
        theme = merchant.theme
        return [f'stores/themes/{theme}/product_detail.html']
    
    def get_context_data(self, **kwargs):
        """Add merchant to context"""
        context = super().get_context_data(**kwargs)
        context['merchant'] = self.object.merchant
        # Get recommended products (related products)
        context['recommended_products'] = Product.objects.filter(
            merchant=self.object.merchant,
            published=True
        ).exclude(pk=self.object.pk)[:4]
        return context


def home_view(request):
    """
    Homepage showing featured stores.
    """
    merchants = Merchant.objects.all().order_by('-created_at')[:6]
    context = {
        'merchants': merchants,
    }
    return render(request, 'stores/home.html', context)


# ============= DASHBOARD VIEWS =============

def dashboard_view(request):
    """
    Modern dashboard with statistics and charts.
    """
    # Get the merchant (for now, get first merchant - in production would be request.user.merchant)
    merchant = Merchant.objects.first()
    
    if not merchant:
        return render(request, 'stores/dashboard/no_merchant.html')
    
    # Date calculations
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # Statistics
    orders_today = Order.objects.filter(merchant=merchant, created_at__date=today).count()
    orders_week = Order.objects.filter(merchant=merchant, created_at__date__gte=week_ago).count()
    orders_month = Order.objects.filter(merchant=merchant, created_at__date__gte=month_ago).count()
    
    total_revenue = Order.objects.filter(merchant=merchant).aggregate(
        total=Sum('total')
    )['total'] or Decimal('0.00')
    
    # Order status breakdown
    delivered_orders = Order.objects.filter(merchant=merchant, status='delivered').count()
    returned_orders = Order.objects.filter(merchant=merchant, status='cancelled').count()
    pending_orders = Order.objects.filter(merchant=merchant, status='pending').count()
    processing_orders = Order.objects.filter(merchant=merchant, status='processing').count()
    
    # Recent orders
    recent_orders = Order.objects.filter(merchant=merchant).order_by('-created_at')[:10]
    
    # Chart data - Orders by status
    status_data = {
        'pending': pending_orders,
        'processing': processing_orders,
        'delivered': delivered_orders,
        'cancelled': returned_orders,
    }
    
    # Daily orders for last 7 days
    daily_orders = []
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        count = Order.objects.filter(merchant=merchant, created_at__date=date).count()
        daily_orders.append({
            'date': date.strftime('%a'),
            'count': count
        })
    
    context = {
        'merchant': merchant,
        'orders_today': orders_today,
        'orders_week': orders_week,
        'orders_month': orders_month,
        'total_revenue': total_revenue,
        'delivered_orders': delivered_orders,
        'returned_orders': returned_orders,
        'pending_orders': pending_orders,
        'processing_orders': processing_orders,
        'recent_orders': recent_orders,
        'status_data': status_data,
        'daily_orders': daily_orders,
    }
    
    return render(request, 'stores/dashboard/index.html', context)


# ============= CART VIEWS =============

def get_cart(request, merchant_slug):
    """Helper function to get cart from session"""
    cart_key = f'cart_{merchant_slug}'
    return request.session.get(cart_key, {})


def save_cart(request, merchant_slug, cart):
    """Helper function to save cart to session"""
    cart_key = f'cart_{merchant_slug}'
    request.session[cart_key] = cart
    request.session.modified = True


def cart_view(request, merchant_slug):
    """Display cart page"""
    merchant = get_object_or_404(Merchant, slug=merchant_slug)
    cart = get_cart(request, merchant_slug)
    
    cart_items = []
    subtotal = Decimal('0.00')
    
    for product_id, item in cart.items():
        product = Product.objects.get(id=product_id)
        quantity = item['quantity']
        total_price = Decimal(str(product.price)) * quantity
        
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'total_price': total_price
        })
        subtotal += total_price
    
    delivery_fee = Decimal('0.00')
    
    # Calculate TVA (19%)
    tva_rate = Decimal('0.19')
    subtotal_ht = subtotal  # Price before tax (net)
    tva_amount = (subtotal_ht * tva_rate).quantize(Decimal('0.01'))
    subtotal_ttc = subtotal_ht + tva_amount  # Price with tax
    total = subtotal_ttc + delivery_fee
    
    context = {
        'merchant': merchant,
        'cart_items': cart_items,
        'cart_count': len(cart_items),
        'subtotal': subtotal,
        'subtotal_ht': subtotal_ht,
        'tva_rate': 19,
        'tva_amount': tva_amount,
        'subtotal_ttc': subtotal_ttc,
        'delivery_fee': delivery_fee,
        'total': total,
    }
    
    theme = merchant.theme
    return render(request, f'stores/themes/{theme}/cart.html', context)


@csrf_exempt
@require_POST
def add_to_cart(request, merchant_slug, product_id):
    """Add product to cart via AJAX"""
    try:
        product = get_object_or_404(Product, id=product_id)
        cart = get_cart(request, merchant_slug)
        
        data = json.loads(request.body)
        quantity = int(data.get('quantity', 1))
        
        if str(product_id) in cart:
            cart[str(product_id)]['quantity'] += quantity
        else:
            cart[str(product_id)] = {
                'quantity': quantity,
                'price': str(product.price)
            }
        
        save_cart(request, merchant_slug, cart)
        
        cart_count = sum(item['quantity'] for item in cart.values())
        
        return JsonResponse({
            'success': True,
            'message': f'{product.name} added to cart!',
            'cart_count': cart_count
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@csrf_exempt
@require_POST
def update_cart(request, merchant_slug, product_id):
    """Update cart item quantity"""
    try:
        cart = get_cart(request, merchant_slug)
        data = json.loads(request.body)
        quantity = int(data.get('quantity', 1))
        
        product = get_object_or_404(Product, id=product_id)
        
        if quantity > 0:
            cart[str(product_id)]['quantity'] = quantity
        else:
            del cart[str(product_id)]
        
        save_cart(request, merchant_slug, cart)
        
        cart_count = sum(item['quantity'] for item in cart.values())
        
        # Calculate item total
        item_total = Decimal(str(product.price)) * quantity if quantity > 0 else Decimal('0')
        
        # Calculate subtotal
        subtotal = Decimal('0')
        for pid, item in cart.items():
            try:
                p = Product.objects.get(id=pid)
                subtotal += p.price * item['quantity']
            except Product.DoesNotExist:
                pass
        
        delivery_fee = Decimal('0') if subtotal >= 50 else Decimal('5.00')
        total = subtotal + delivery_fee
        
        return JsonResponse({
            'success': True,
            'message': 'Cart updated',
            'cart_count': cart_count,
            'item_total': str(item_total),
            'subtotal': str(subtotal),
            'delivery_fee': str(delivery_fee),
            'total': str(total)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@csrf_exempt
@require_POST
def remove_from_cart(request, merchant_slug, product_id):
    """Remove item from cart"""
    try:
        cart = get_cart(request, merchant_slug)
        
        if str(product_id) in cart:
            del cart[str(product_id)]
            save_cart(request, merchant_slug, cart)
        
        cart_count = sum(item['quantity'] for item in cart.values())
        
        # Calculate subtotal
        subtotal = Decimal('0')
        for pid, item in cart.items():
            try:
                p = Product.objects.get(id=pid)
                subtotal += p.price * item['quantity']
            except Product.DoesNotExist:
                pass
        
        delivery_fee = Decimal('0') if subtotal >= 50 else Decimal('5.00')
        total = subtotal + delivery_fee
        
        return JsonResponse({
            'success': True,
            'message': 'Item removed from cart',
            'cart_count': cart_count,
            'subtotal': str(subtotal),
            'delivery_fee': str(delivery_fee),
            'total': str(total)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


def checkout_view(request, merchant_slug):
    """Display checkout page"""
    merchant = get_object_or_404(Merchant, slug=merchant_slug)
    cart = get_cart(request, merchant_slug)
    
    if not cart:
        return redirect('stores:cart', merchant_slug=merchant_slug)
    
    cart_items = []
    subtotal = Decimal('0.00')
    
    for product_id, item in cart.items():
        product = Product.objects.get(id=product_id)
        quantity = item['quantity']
        total_price = Decimal(str(product.price)) * quantity
        
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'total_price': total_price
        })
        subtotal += total_price
    
    delivery_fee = Decimal('0.00')
    
    # Calculate TVA (19%)
    tva_rate = Decimal('0.19')
    subtotal_ht = subtotal  # Price before tax (net)
    tva_amount = (subtotal_ht * tva_rate).quantize(Decimal('0.01'))
    subtotal_ttc = subtotal_ht + tva_amount  # Price with tax
    total = subtotal_ttc + delivery_fee
    
    context = {
        'merchant': merchant,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'subtotal_ht': subtotal_ht,
        'tva_rate': 19,
        'tva_amount': tva_amount,
        'subtotal_ttc': subtotal_ttc,
        'delivery_fee': delivery_fee,
        'total': total,
    }
    
    theme = merchant.theme
    return render(request, f'stores/themes/{theme}/checkout.html', context)


@require_POST
def process_checkout(request, merchant_slug):
    """Process checkout and create order"""
    merchant = get_object_or_404(Merchant, slug=merchant_slug)
    cart = get_cart(request, merchant_slug)
    
    if not cart:
        return redirect('stores:cart', merchant_slug=merchant_slug)
    
    # Get form data
    customer_name = request.POST.get('customer_name')
    customer_email = request.POST.get('customer_email')
    customer_phone = request.POST.get('customer_phone')
    address = request.POST.get('address')
    city = request.POST.get('city')
    postal_code = request.POST.get('postal_code')
    notes = request.POST.get('notes', '')
    
    # Validate required fields
    if not all([customer_name, customer_email, customer_phone, address, city, postal_code]):
        messages.error(request, 'Please fill in all required fields.')
        return redirect('stores:checkout', merchant_slug=merchant_slug)
    
    # Validate cart items and stock availability
    cart_items = []
    for product_id, item in cart.items():
        try:
            product = Product.objects.get(id=product_id, merchant=merchant, published=True)
            quantity = item['quantity']
            
            # Check if product is still available
            if not product.published:
                messages.error(request, f'{product.name} is no longer available.')
                return redirect('stores:cart', merchant_slug=merchant_slug)
            
            # Check stock availability
            if product.stock_quantity < quantity:
                messages.error(request, f'Insufficient stock for {product.name}. Only {product.stock_quantity} available.')
                return redirect('stores:cart', merchant_slug=merchant_slug)
            
            cart_items.append((product, quantity))
        except Product.DoesNotExist:
            messages.error(request, 'Some products in your cart are no longer available.')
            return redirect('stores:cart', merchant_slug=merchant_slug)
    
    # Calculate totals
    subtotal = Decimal('0.00')
    for product, quantity in cart_items:
        subtotal += Decimal(str(product.price)) * quantity
    
    delivery_fee = Decimal('0.00')
    
    # Calculate TVA (19%)
    tva_rate = Decimal('0.19')
    subtotal_ht = subtotal  # Price before tax (net)
    tva_amount = (subtotal_ht * tva_rate).quantize(Decimal('0.01'))
    subtotal_ttc = subtotal_ht + tva_amount  # Price with tax
    total = subtotal_ttc + delivery_fee
    
    # Create order
    order = Order.objects.create(
        merchant=merchant,
        customer_name=customer_name,
        customer_email=customer_email,
        customer_phone=customer_phone,
        address=address,
        city=city,
        postal_code=postal_code,
        notes=notes,
        subtotal=subtotal_ht,
        tva_amount=tva_amount,
        delivery_fee=delivery_fee,
        total=total,
        payment_method='cod',
        status='pending'
    )
    
    # Create order items and update stock
    for product, quantity in cart_items:
        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=quantity,
            price=product.price
        )
        # Update stock quantity
        product.stock_quantity -= quantity
        product.save()
    
    # Clear cart
    save_cart(request, merchant_slug, {})
    
    return redirect('stores:order_success', merchant_slug=merchant_slug, order_number=order.order_number)


def order_success_view(request, merchant_slug, order_number):
    """Order confirmation page"""
    merchant = get_object_or_404(Merchant, slug=merchant_slug)
    order = get_object_or_404(Order, merchant=merchant, order_number=order_number)
    
    context = {
        'merchant': merchant,
        'order': order,
    }
    
    theme = merchant.theme
    return render(request, f'stores/themes/{theme}/order_success.html', context)
