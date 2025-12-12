from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.db.models import Count, Sum, Q, F
from django.db.models.functions import TruncDate
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.template.loader import render_to_string
from django.utils import timezone
from datetime import timedelta
import json
from stores.models import Product, Merchant, Category, Order, OrderItem
from .forms import ProductForm, MerchantSettingsForm, CategoryForm


class MerchantOwnerMixin(UserPassesTestMixin):
    """
    Mixin to ensure only the merchant owner can access their data.
    Prevents unauthorized access to other merchants' data.
    """
    def test_func(self):
        """Check if the user owns the merchant profile"""
        obj = self.get_object()
        if isinstance(obj, Product):
            return obj.merchant.user == self.request.user
        elif isinstance(obj, Merchant):
            return obj.user == self.request.user
        elif isinstance(obj, Category):
            return obj.merchant.user == self.request.user
        elif isinstance(obj, Order):
            return obj.merchant.user == self.request.user
        return False


@login_required
def dashboard_home(request):
    """
    Dashboard home page showing merchant statistics and overview.
    """
    merchant = request.user.merchant
    
    # Get statistics
    total_products = merchant.products.count()
    published_products = merchant.products.filter(published=True).count()
    total_stock = merchant.products.aggregate(Sum('stock_quantity'))['stock_quantity__sum'] or 0
    
    # Get recent products
    recent_products = merchant.products.order_by('-created_at')[:5]
    
    # Order Statistics
    total_orders = Order.objects.filter(merchant=merchant).count()
    total_revenue = Order.objects.filter(
        merchant=merchant, 
        status__in=['confirmed', 'processing', 'shipped', 'delivered']
    ).aggregate(Sum('total'))['total__sum'] or 0
    
    # Order Status Distribution
    order_status_data = {
        'pending': Order.objects.filter(merchant=merchant, status='pending').count(),
        'confirmed': Order.objects.filter(merchant=merchant, status='confirmed').count(),
        'processing': Order.objects.filter(merchant=merchant, status='processing').count(),
        'shipped': Order.objects.filter(merchant=merchant, status='shipped').count(),
        'delivered': Order.objects.filter(merchant=merchant, status='delivered').count(),
        'cancelled': Order.objects.filter(merchant=merchant, status='cancelled').count(),
    }
    
    # Daily Revenue for last 14 days
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=13)
    
    daily_revenue = Order.objects.filter(
        merchant=merchant,
        created_at__date__gte=start_date,
        created_at__date__lte=end_date,
        status__in=['confirmed', 'processing', 'shipped', 'delivered']
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        revenue=Sum('total'),
        orders=Count('id')
    ).order_by('date')
    
    # Fill missing dates with 0
    revenue_dict = {item['date']: {'revenue': float(item['revenue']), 'orders': item['orders']} for item in daily_revenue}
    daily_revenue_data = []
    daily_orders_data = []
    date_labels = []
    
    current_date = start_date
    while current_date <= end_date:
        date_labels.append(current_date.strftime('%b %d'))
        data = revenue_dict.get(current_date, {'revenue': 0, 'orders': 0})
        daily_revenue_data.append(data['revenue'])
        daily_orders_data.append(data['orders'])
        current_date += timedelta(days=1)
    
    # Best Selling Products (Top 5)
    best_selling = OrderItem.objects.filter(
        order__merchant=merchant,
        order__status__in=['confirmed', 'processing', 'shipped', 'delivered'],
        product__isnull=False
    ).values(
        'product__title'
    ).annotate(
        total_sold=Sum('quantity')
    ).order_by('-total_sold')[:5]
    
    best_selling_data = {
        'labels': [item['product__title'][:20] + '...' if len(item['product__title']) > 20 else item['product__title'] for item in best_selling],
        'data': [item['total_sold'] for item in best_selling]
    }
    
    context = {
        'merchant': merchant,
        'total_products': total_products,
        'published_products': published_products,
        'total_stock': total_stock,
        'recent_products': recent_products,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'order_status_data': json.dumps(order_status_data),
        'daily_revenue_data': json.dumps(daily_revenue_data),
        'daily_orders_data': json.dumps(daily_orders_data),
        'date_labels': json.dumps(date_labels),
        'best_selling_data': json.dumps(best_selling_data),
    }
    
    return render(request, 'dashboard/home.html', context)


class ProductListView(LoginRequiredMixin, ListView):
    """
    List all products for the logged-in merchant.
    """
    model = Product
    template_name = 'dashboard/product_list.html'
    context_object_name = 'products'
    paginate_by = 10
    
    def get_queryset(self):
        """Return only products belonging to the current merchant"""
        return Product.objects.filter(merchant=self.request.user.merchant).order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        """Add merchant to context"""
        context = super().get_context_data(**kwargs)
        context['merchant'] = self.request.user.merchant
        return context


class ProductCreateView(LoginRequiredMixin, CreateView):
    """
    Create a new product for the merchant's store.
    """
    model = Product
    form_class = ProductForm
    template_name = 'dashboard/product_form.html'
    success_url = reverse_lazy('dashboard:product_list')
    
    def get_form_kwargs(self):
        """Pass merchant to form"""
        kwargs = super().get_form_kwargs()
        kwargs['merchant'] = self.request.user.merchant
        return kwargs
    
    def form_valid(self, form):
        """Associate the product with the current merchant and save secondary images"""
        form.instance.merchant = self.request.user.merchant
        response = super().form_valid(form)
        # Save secondary images
        form.save_secondary_images(self.object)
        messages.success(self.request, 'Product created successfully!')
        return response
    
    def get_context_data(self, **kwargs):
        """Add page title to context"""
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add New Product'
        return context


class ProductUpdateView(LoginRequiredMixin, MerchantOwnerMixin, UpdateView):
    """
    Update an existing product.
    Only the owner can edit their products.
    """
    model = Product
    form_class = ProductForm
    template_name = 'dashboard/product_form.html'
    success_url = reverse_lazy('dashboard:product_list')
    
    def get_form_kwargs(self):
        """Pass merchant to form"""
        kwargs = super().get_form_kwargs()
        kwargs['merchant'] = self.request.user.merchant
        return kwargs
    
    def form_valid(self, form):
        """Show success message and save secondary images"""
        response = super().form_valid(form)
        # Save secondary images (only adds new ones)
        form.save_secondary_images(self.object)
        messages.success(self.request, 'Product updated successfully!')
        return response
    
    def get_context_data(self, **kwargs):
        """Add page title and existing secondary images to context"""
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit Product'
        context['existing_secondary_images'] = self.object.secondary_images.all()
        return context


class ProductDeleteView(LoginRequiredMixin, MerchantOwnerMixin, DeleteView):
    """
    Delete a product.
    Only the owner can delete their products.
    """
    model = Product
    template_name = 'dashboard/product_confirm_delete.html'
    success_url = reverse_lazy('dashboard:product_list')
    
    def delete(self, request, *args, **kwargs):
        """Show success message"""
        messages.success(self.request, 'Product deleted successfully!')
        return super().delete(request, *args, **kwargs)


@login_required
def merchant_settings(request):
    """
    View for updating merchant store settings.
    """
    merchant = request.user.merchant
    
    if request.method == 'POST':
        form = MerchantSettingsForm(request.POST, request.FILES, instance=merchant)
        if form.is_valid():
            form.save()
            messages.success(request, 'Store settings updated successfully!')
            return redirect('dashboard:settings')
    else:
        form = MerchantSettingsForm(instance=merchant)
    
    context = {
        'form': form,
        'merchant': merchant,
    }
    
    return render(request, 'dashboard/settings.html', context)


@login_required
def preview_store(request):
    """
    Preview the public store without leaving the dashboard.
    """
    merchant = request.user.merchant
    return redirect('stores:storefront', merchant_slug=merchant.slug)


# Category Views

class CategoryListView(LoginRequiredMixin, ListView):
    """
    List all categories for the logged-in merchant.
    """
    model = Category
    template_name = 'dashboard/category_list.html'
    context_object_name = 'categories'
    paginate_by = 20
    
    def get_queryset(self):
        """Return only categories belonging to the current merchant"""
        return Category.objects.filter(merchant=self.request.user.merchant).annotate(
            product_count=Count('products')
        ).order_by('name')
    
    def get_context_data(self, **kwargs):
        """Add merchant to context"""
        context = super().get_context_data(**kwargs)
        context['merchant'] = self.request.user.merchant
        return context


class CategoryCreateView(LoginRequiredMixin, CreateView):
    """
    Create a new category for the merchant's store.
    """
    model = Category
    form_class = CategoryForm
    template_name = 'dashboard/category_form.html'
    success_url = reverse_lazy('dashboard:category_list')
    
    def form_valid(self, form):
        """Associate the category with the current merchant"""
        form.instance.merchant = self.request.user.merchant
        messages.success(self.request, 'Category created successfully!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        """Add page title to context"""
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add New Category'
        return context


class CategoryUpdateView(LoginRequiredMixin, MerchantOwnerMixin, UpdateView):
    """
    Update an existing category.
    Only the owner can edit their categories.
    """
    model = Category
    form_class = CategoryForm
    template_name = 'dashboard/category_form.html'
    success_url = reverse_lazy('dashboard:category_list')
    
    def form_valid(self, form):
        """Show success message"""
        messages.success(self.request, 'Category updated successfully!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        """Add page title to context"""
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit Category'
        return context


class CategoryDeleteView(LoginRequiredMixin, MerchantOwnerMixin, DeleteView):
    """
    Delete a category.
    Only the owner can delete their categories.
    """
    model = Category
    template_name = 'dashboard/category_confirm_delete.html'
    success_url = reverse_lazy('dashboard:category_list')
    
    def delete(self, request, *args, **kwargs):
        """Show success message"""
        messages.success(self.request, 'Category deleted successfully!')
        return super().delete(request, *args, **kwargs)


# Order Views

class OrderListView(LoginRequiredMixin, ListView):
    """
    List all orders for the logged-in merchant.
    """
    model = Order
    template_name = 'dashboard/order_list.html'
    context_object_name = 'orders'
    paginate_by = 20
    
    def get_queryset(self):
        """Return only orders belonging to the current merchant"""
        queryset = Order.objects.filter(merchant=self.request.user.merchant).prefetch_related('items__product')
        
        # Filter by status if provided
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Search by order number or customer name
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(order_number__icontains=search) |
                Q(customer_name__icontains=search) |
                Q(customer_email__icontains=search)
            )
        
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        """Add merchant and filters to context"""
        context = super().get_context_data(**kwargs)
        context['merchant'] = self.request.user.merchant
        context['status_choices'] = Order.STATUS_CHOICES
        context['current_status'] = self.request.GET.get('status', '')
        context['search_query'] = self.request.GET.get('search', '')
        
        # Order statistics
        merchant = self.request.user.merchant
        context['pending_count'] = Order.objects.filter(merchant=merchant, status='pending').count()
        context['confirmed_count'] = Order.objects.filter(merchant=merchant, status='confirmed').count()
        context['processing_count'] = Order.objects.filter(merchant=merchant, status='processing').count()
        context['delivered_count'] = Order.objects.filter(merchant=merchant, status='delivered').count()
        
        # Mark all unseen orders as seen when visiting this page
        Order.objects.filter(merchant=merchant, seen=False).update(seen=True)
        
        return context


class OrderDetailView(LoginRequiredMixin, MerchantOwnerMixin, DetailView):
    """
    View detailed information about a specific order.
    """
    model = Order
    template_name = 'dashboard/order_detail.html'
    context_object_name = 'order'
    
    def get_queryset(self):
        """Prefetch related items for efficiency"""
        return Order.objects.filter(merchant=self.request.user.merchant).prefetch_related('items__product')
    
    def get_context_data(self, **kwargs):
        """Add merchant to context"""
        context = super().get_context_data(**kwargs)
        context['merchant'] = self.request.user.merchant
        context['status_choices'] = Order.STATUS_CHOICES
        return context


@login_required
@require_POST
def update_order_status(request, pk):
    """
    Update order status via AJAX.
    """
    order = get_object_or_404(Order, pk=pk, merchant=request.user.merchant)
    new_status = request.POST.get('status')
    
    if new_status in dict(Order.STATUS_CHOICES):
        order.status = new_status
        order.save()
        
        messages.success(request, f'Order {order.order_number} status updated to {order.get_status_display()}')
        
        return JsonResponse({
            'success': True,
            'message': f'Order status updated to {order.get_status_display()}',
            'status': new_status,
            'status_display': order.get_status_display()
        })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid status'
    }, status=400)


@login_required
def accept_order(request, pk):
    """
    Accept/confirm an order.
    """
    order = get_object_or_404(Order, pk=pk, merchant=request.user.merchant)
    order.status = 'confirmed'
    order.save()
    
    messages.success(request, f'Order {order.order_number} has been accepted!')
    return redirect('dashboard:order_detail', pk=order.pk)


@login_required
def reject_order(request, pk):
    """
    Reject/cancel an order.
    """
    order = get_object_or_404(Order, pk=pk, merchant=request.user.merchant)
    order.status = 'cancelled'
    order.save()
    
    messages.success(request, f'Order {order.order_number} has been cancelled.')
    return redirect('dashboard:order_detail', pk=order.pk)


@login_required
def invoice_view(request, pk):
    """
    Display a printable HTML invoice for an order.
    Opens in a new tab with print-friendly styling.
    """
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        pk=pk,
        merchant=request.user.merchant
    )
    merchant = request.user.merchant
    
    # Generate unique invoice number
    invoice_number = f"INV-{order.order_number.replace('ORD-', '')}"
    
    # Check if auto_print is requested
    auto_print = request.GET.get('print', 'false').lower() == 'true'
    
    context = {
        'order': order,
        'merchant': merchant,
        'invoice_number': invoice_number,
        'auto_print': auto_print,
    }
    
    return render(request, 'dashboard/invoice.html', context)


@login_required
def invoice_pdf(request, pk):
    """
    Generate and return a PDF invoice for an order.
    Uses weasyprint or falls back to HTML response.
    """
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        pk=pk,
        merchant=request.user.merchant
    )
    merchant = request.user.merchant
    
    # Generate unique invoice number
    invoice_number = f"INV-{order.order_number.replace('ORD-', '')}"
    
    context = {
        'order': order,
        'merchant': merchant,
        'invoice_number': invoice_number,
        'auto_print': False,
        'request': request,
    }
    
    # Use xhtml2pdf for PDF generation (works on Windows without GTK)
    try:
        from xhtml2pdf import pisa
        from django.template.loader import render_to_string
        from io import BytesIO
        
        html_string = render_to_string('dashboard/invoice_pdf.html', context, request=request)
        
        # Create PDF
        result = BytesIO()
        pdf = pisa.pisaDocument(BytesIO(html_string.encode("UTF-8")), result)
        
        if not pdf.err:
            response = HttpResponse(result.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="invoice_{invoice_number}.pdf"'
            return response
        else:
            messages.error(request, 'Error generating PDF. Displaying printable HTML instead.')
            return render(request, 'dashboard/invoice.html', context)
        
    except ImportError:
        # Fallback: Return HTML that can be printed as PDF
        messages.info(request, 'PDF generation requires xhtml2pdf. Install with: pip install xhtml2pdf')
        return render(request, 'dashboard/invoice.html', context)


@login_required
def chart_data_api(request):
    """
    API endpoint to fetch real-time chart data for dashboard.
    Returns JSON with all chart data for dynamic updates.
    """
    merchant = request.user.merchant
    
    # Date range
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=13)
    
    # Order Status Distribution
    order_status_data = {
        'pending': Order.objects.filter(merchant=merchant, status='pending').count(),
        'confirmed': Order.objects.filter(merchant=merchant, status='confirmed').count(),
        'processing': Order.objects.filter(merchant=merchant, status='processing').count(),
        'shipped': Order.objects.filter(merchant=merchant, status='shipped').count(),
        'delivered': Order.objects.filter(merchant=merchant, status='delivered').count(),
        'cancelled': Order.objects.filter(merchant=merchant, status='cancelled').count(),
    }
    
    # Daily Revenue
    daily_revenue = Order.objects.filter(
        merchant=merchant,
        created_at__date__gte=start_date,
        created_at__date__lte=end_date,
        status__in=['confirmed', 'processing', 'shipped', 'delivered']
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        revenue=Sum('total'),
        orders=Count('id')
    ).order_by('date')
    
    revenue_dict = {item['date']: {'revenue': float(item['revenue']), 'orders': item['orders']} for item in daily_revenue}
    daily_revenue_data = []
    daily_orders_data = []
    date_labels = []
    
    current_date = start_date
    while current_date <= end_date:
        date_labels.append(current_date.strftime('%b %d'))
        data = revenue_dict.get(current_date, {'revenue': 0, 'orders': 0})
        daily_revenue_data.append(data['revenue'])
        daily_orders_data.append(data['orders'])
        current_date += timedelta(days=1)
    
    # Best Selling Products
    best_selling = OrderItem.objects.filter(
        order__merchant=merchant,
        order__status__in=['confirmed', 'processing', 'shipped', 'delivered'],
        product__isnull=False
    ).values(
        'product__title'
    ).annotate(
        total_sold=Sum('quantity')
    ).order_by('-total_sold')[:5]
    
    best_selling_data = {
        'labels': [item['product__title'][:20] + '...' if len(item['product__title']) > 20 else item['product__title'] for item in best_selling],
        'data': [item['total_sold'] for item in best_selling]
    }
    
    # Summary stats
    total_orders = Order.objects.filter(merchant=merchant).count()
    total_revenue = Order.objects.filter(
        merchant=merchant, 
        status__in=['confirmed', 'processing', 'shipped', 'delivered']
    ).aggregate(Sum('total'))['total__sum'] or 0
    
    return JsonResponse({
        'order_status_data': order_status_data,
        'daily_revenue_data': daily_revenue_data,
        'daily_orders_data': daily_orders_data,
        'date_labels': date_labels,
        'best_selling_data': best_selling_data,
        'total_orders': total_orders,
        'total_revenue': float(total_revenue),
    })

