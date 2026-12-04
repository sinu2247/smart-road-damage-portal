from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.utils import timezone
from .mongo import get_complaints, get_repairs

CATEGORIES = ["Pothole", "Damaged Road", "Broken Footpath", "Open Manhole", "Waterlogging", "Streetlight or Signage", "Other"]
SEVERITIES = ["Low", "Medium", "High", "Critical"]
STATUSES = ["Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Rejected"]

def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "home.html")

def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not email or not password:
            messages.error(request, "Please fill in all the fields.")
        elif password != confirm_password:
            messages.error(request, "The passwords do not match.")
        elif len(password) < 8:
            messages.error(request, "Please use a password with at least 8 characters.")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "That username is already taken.")
        elif User.objects.filter(email=email).exists():
            messages.error(request, "That email address is already registered.")
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            login(request, user)
            messages.success(request, "Your account has been created.")
            return redirect("dashboard")

    return render(request, "register.html")

def user_login(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Username or password is incorrect.")

    return render(request, "login.html")

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")

def is_officer(user):
    # Create an officer/admin account with createsuperuser, or mark a user as staff in Django admin.
    return user.is_staff or user.is_superuser

def get_complaint_or_404(complaint_id):
    try:
        return get_complaints().find_one({"_id": ObjectId(complaint_id)})
    except (InvalidId, ValueError):
        return None

@login_required
def dashboard(request):
    collection = get_complaints()
    officer = is_officer(request.user)
    query = {} if officer else {"created_by_id": request.user.id}

    total = collection.count_documents(query)
    pending = collection.count_documents({**query, "status": {"$nin": ["Resolved", "Rejected"]}})
    resolved = collection.count_documents({**query, "status": "Resolved"})
    critical = collection.count_documents({**query, "severity": "Critical"})

    category_counts = list(collection.aggregate([
        {"$match": query},
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$project": {"category": "$_id", "count": 1, "_id": 0}},
        {"$sort": {"count": -1}},
    ]))

    recent = list(collection.find(query).sort("created_at", -1).limit(5))
    for item in recent:
        item["id"] = str(item["_id"])
    return render(request, "dashboard.html", {
        "total": total, "pending": pending, "resolved": resolved,
        "critical": critical, "category_counts": category_counts,
        "recent": recent, "officer": officer,
    })

@login_required
def complaint_list(request):
    officer = is_officer(request.user)
    query = {} if officer else {"created_by_id": request.user.id}

    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    category = request.GET.get("category", "").strip()

    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"location": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
        ]
    if status:
        query["status"] = status
    if category:
        query["category"] = category

    complaints = list(get_complaints().find(query).sort("created_at", -1))
    for item in complaints:
        item["id"] = str(item["_id"])
    return render(request, "complaint_list.html", {
        "complaints": complaints, "search": search, "selected_status": status,
        "selected_category": category, "statuses": STATUSES, "categories": CATEGORIES,
    })

@login_required
def complaint_create(request):
    if request.method == "POST":
        data = read_form(request)
        error = validate_form(data)
        if error:
            messages.error(request, error)
            return render(request, "complaint_form.html", {"form_data": data, "categories": CATEGORIES, "severities": SEVERITIES, "page_title": "Report Road Damage"})

        now = timezone.now()
        complaint = {
            **data,
            "created_by_id": request.user.id,
            "created_by": request.user.username,
            "status": "Submitted",
            "assigned_officer": "",
            "created_at": now,
            "updated_at": now,
            "updates": [{"status": "Submitted", "note": "Complaint submitted.", "updated_by": request.user.username, "updated_at": now}],
        }
        result = get_complaints().insert_one(complaint)
        messages.success(request, "Your complaint has been submitted.")
        return redirect("complaint_detail", complaint_id=str(result.inserted_id))

    return render(request, "complaint_form.html", {"categories": CATEGORIES, "severities": SEVERITIES, "page_title": "Report Road Damage"})

@login_required
def complaint_detail(request, complaint_id):
    complaint = get_complaint_or_404(complaint_id)
    if not complaint:
        messages.error(request, "Complaint not found.")
        return redirect("complaint_list")
    if not is_officer(request.user) and complaint.get("created_by_id") != request.user.id:
        messages.error(request, "You can only view complaints submitted from your account.")
        return redirect("complaint_list")
    complaint["id"] = str(complaint["_id"])
    return render(request, "complaint_detail.html", {"complaint": complaint, "officer": is_officer(request.user), "statuses": STATUSES})

@login_required
def complaint_edit(request, complaint_id):
    complaint = get_complaint_or_404(complaint_id)
    if not complaint:
        messages.error(request, "Complaint not found.")
        return redirect("complaint_list")
    if not is_officer(request.user) and complaint.get("created_by_id") != request.user.id:
        messages.error(request, "You cannot edit this complaint.")
        return redirect("complaint_list")
    if complaint.get("status") in ["Resolved", "Rejected"] and not is_officer(request.user):
        messages.error(request, "Closed complaints cannot be edited.")
        return redirect("complaint_detail", complaint_id=complaint_id)

    if request.method == "POST":
        data = read_form(request)
        error = validate_form(data)
        if error:
            messages.error(request, error)
            return render(request, "complaint_form.html", {"form_data": data, "categories": CATEGORIES, "severities": SEVERITIES, "page_title": "Edit Complaint"})
        get_complaints().update_one({"_id": complaint["_id"]}, {"$set": {**data, "updated_at": timezone.now()}})
        messages.success(request, "Complaint details updated.")
        return redirect("complaint_detail", complaint_id=complaint_id)

    return render(request, "complaint_form.html", {"form_data": complaint, "categories": CATEGORIES, "severities": SEVERITIES, "page_title": "Edit Complaint"})

@login_required
def complaint_delete(request, complaint_id):
    complaint = get_complaint_or_404(complaint_id)
    if not complaint:
        messages.error(request, "Complaint not found.")
        return redirect("complaint_list")
    if not is_officer(request.user) and complaint.get("created_by_id") != request.user.id:
        messages.error(request, "You cannot delete this complaint.")
        return redirect("complaint_list")

    if request.method == "POST":
        get_complaints().delete_one({"_id": complaint["_id"]})
        get_repairs().delete_many({"complaint_id": complaint_id})
        messages.success(request, "Complaint deleted.")
        return redirect("complaint_list")
    complaint["id"] = str(complaint["_id"])
    return render(request, "complaint_confirm_delete.html", {"complaint": complaint})

@login_required
def update_status(request, complaint_id):
    if not is_officer(request.user):
        messages.error(request, "Only a municipal officer can update complaint status.")
        return redirect("complaint_detail", complaint_id=complaint_id)
    complaint = get_complaint_or_404(complaint_id)
    if not complaint:
        messages.error(request, "Complaint not found.")
        return redirect("complaint_list")

    if request.method == "POST":
        new_status = request.POST.get("status", "")
        note = request.POST.get("note", "").strip()
        assigned_officer = request.POST.get("assigned_officer", "").strip()
        if new_status not in STATUSES:
            messages.error(request, "Please choose a valid status.")
        else:
            now = timezone.now()
            get_complaints().update_one(
                {"_id": complaint["_id"]},
                {"$set": {"status": new_status, "assigned_officer": assigned_officer, "updated_at": now},
                 "$push": {"updates": {"status": new_status, "note": note or "Status updated.", "updated_by": request.user.username, "updated_at": now}}}
            )
            get_repairs().insert_one({
                "complaint_id": complaint_id, "status": new_status,
                "note": note or "Status updated.", "updated_by": request.user.username,
                "updated_at": now,
            })
            messages.success(request, "Complaint status updated.")
    return redirect("complaint_detail", complaint_id=complaint_id)

def read_form(request):
    return {
        "title": request.POST.get("title", "").strip(),
        "category": request.POST.get("category", "").strip(),
        "location": request.POST.get("location", "").strip(),
        "area": request.POST.get("area", "").strip(),
        "severity": request.POST.get("severity", "").strip(),
        "description": request.POST.get("description", "").strip(),
    }

def validate_form(data):
    for field in ["title", "category", "location", "severity", "description"]:
        if not data.get(field):
            return "Please complete all required fields."
    if data["category"] not in CATEGORIES:
        return "Please select a valid complaint category."
    if data["severity"] not in SEVERITIES:
        return "Please select a valid severity level."
    if len(data["description"]) < 10:
        return "Please provide a little more detail (at least 10 characters)."
    return None
