from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CategoryForm, EquipmentForm
from .models import Category, Equipment, Loan


# 一覧（ログイン不要）
def equipment_list(request):
    items = Equipment.objects.select_related("category").prefetch_related("loans")
    category_id = request.GET.get("category")
    if category_id:
        items = items.filter(category_id=category_id)
    categories = Category.objects.all()
    return render(
        request,
        "equipment/list.html",
        {"items": items, "categories": categories, "selected_category": category_id},
    )


# 登録
@login_required
def equipment_create(request):
    if request.method == "POST":
        form = EquipmentForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("equipment:list")
    else:
        form = EquipmentForm()
    return render(request, "equipment/form.html", {"form": form})


# 編集（instance=item が「更新」の目印）
@login_required
def equipment_update(request, pk):
    item = get_object_or_404(Equipment, pk=pk)
    if request.method == "POST":
        form = EquipmentForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            return redirect("equipment:list")
    else:
        form = EquipmentForm(instance=item)
    return render(request, "equipment/form.html", {"form": form})


# 削除（GET は確認画面、POST で削除）
@login_required
def equipment_delete(request, pk):
    item = get_object_or_404(Equipment, pk=pk)
    if request.method == "POST":
        item.delete()
        return redirect("equipment:list")
    return render(request, "equipment/confirm_delete.html", {"item": item})


# 貸出（Loan を1件作り、状態を lent にする）
@login_required
def equipment_lend(request, pk):
    item = get_object_or_404(Equipment, pk=pk)
    if request.method == "POST" and item.status == "available":
        try:
            days = int(request.POST.get("days", "7"))
        except (TypeError, ValueError):
            days = 7
        if days not in (3, 7, 14):
            days = 7
        Loan.objects.create(
            equipment=item,
            borrower=request.user,
            due_date=timezone.localdate() + timedelta(days=days),
        )
        item.status = "lent"
        item.save()
    return redirect("equipment:list")


# 返却（履歴は消さず、returned_at に時刻を入れる）
@login_required
def equipment_return(request, pk):
    item = get_object_or_404(Equipment, pk=pk)
    if request.method == "POST":
        loan = item.current_loan
        if loan:
            loan.returned_at = timezone.now()
            loan.save()
        item.status = "available"
        item.save()
    return redirect("equipment:list")


# 自分の貸出
@login_required
def my_loans(request):
    loans = Loan.objects.filter(borrower=request.user).select_related("equipment")
    return render(request, "equipment/my_loans.html", {"loans": loans})


@login_required
def loan_return(request, pk):
    loan = get_object_or_404(
        Loan.objects.select_related("equipment"),
        pk=pk,
        borrower=request.user,
        returned_at__isnull=True,
    )
    if request.method == "POST":
        loan.returned_at = timezone.now()
        loan.save(update_fields=["returned_at"])
        loan.equipment.status = "available"
        loan.equipment.save(update_fields=["status"])
    return redirect("equipment:my_loans")


@login_required
def equipment_history(request, pk):
    item = get_object_or_404(Equipment, pk=pk)
    loans = item.loans.select_related("borrower")
    return render(
        request,
        "equipment/history.html",
        {"item": item, "loans": loans},
    )


@login_required
def category_list(request):
    categories = Category.objects.all()
    return render(
        request,
        "equipment/category_list.html",
        {"categories": categories},
    )


@login_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("equipment:category_list")
    else:
        form = CategoryForm()
    return render(request, "equipment/category_form.html", {"form": form})


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            return redirect("equipment:category_list")
    else:
        form = CategoryForm(instance=category)
    return render(
        request,
        "equipment/category_form.html",
        {"form": form, "category": category},
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        category.delete()
        return redirect("equipment:category_list")
    return render(
        request,
        "equipment/category_confirm_delete.html",
        {"category": category},
    )
