import os
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import current_user
from config import Config
from extensions import db, login_manager, csrf
from models import User, Event, TicketType, Merchandise, CartItem, Order, OrderItem, Review, Job, Application, Service, Offer, Collaboration
from auth import auth_bp
from werkzeug.utils import secure_filename

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    app.register_blueprint(auth_bp)
    import logging
    from logging.handlers import RotatingFileHandler
    handler = RotatingFileHandler("event_manager_security.log", maxBytes=1000000, backupCount=3)
    handler.setLevel(logging.WARNING)
    app.logger.addHandler(handler)
    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' https: data:; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
        return response
    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("Unhandled application error")
        db.session.rollback()
        return render_template("error.html", code=500, message="An unexpected error occurred. Please try again later."), 500

    def role_required(*roles):
        from functools import wraps
        from flask_login import login_required
        def decorator(fn):
            @wraps(fn)
            @login_required
            def wrapped(*args, **kwargs):
                if current_user.role not in roles:
                    flash("This area is not available for your account type.", "error")
                    return redirect(url_for("dashboard"))
                return fn(*args, **kwargs)
            return wrapped
        return decorator

    @app.context_processor
    def inject_globals():
        return {"cart_count": sum(i.quantity for i in current_user.cart_items) if current_user.is_authenticated and current_user.role == "audience" else 0}

    @app.route("/")
    def index():
        events = Event.query.filter_by(published=True).order_by(Event.starts_at.asc()).all()
        return render_template("index.html", events=events)

    @app.route("/dashboard")
    @role_required("audience", "artist", "provider")
    def dashboard():
        if current_user.role == "artist":
            return render_template("dashboard_artist.html",
                events=Event.query.filter_by(artist_id=current_user.id).all(),
                jobs=Job.query.filter_by(artist_id=current_user.id).all())
        if current_user.role == "provider":
            return render_template("dashboard_provider.html",
                services=Service.query.filter_by(provider_id=current_user.id).all(),
                offers=Offer.query.join(Service).filter(Service.provider_id == current_user.id).all(),
                collaborations=Collaboration.query.filter_by(recipient_id=current_user.id).all())
        return render_template("dashboard_audience.html", orders=Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all())

    @app.route("/events")
    def events():
        q = Event.query.filter_by(published=True)
        category, location, date = request.args.get("category"), request.args.get("location"), request.args.get("date")
        if category: q = q.filter(Event.category.ilike(f"%{category}%"))
        if location: q = q.filter(Event.location.ilike(f"%{location}%"))
        if date:
            try: q = q.filter(db.func.date(Event.starts_at) == date)
            except ValueError: pass
        return render_template("events.html", events=q.order_by(Event.starts_at).all())

    @app.route("/events/<int:event_id>")
    def event_detail(event_id):
        event = db.get_or_404(Event, event_id)
        return render_template("event_detail.html", event=event)

    @app.route("/artist/events/new", methods=["GET", "POST"])
    @role_required("artist")
    def event_new():
        if request.method == "POST":
            try:
                starts = datetime.fromisoformat(request.form["starts_at"])
                price = float(request.form["ticket_price"]); qty = int(request.form["ticket_quantity"])
                if price < 0 or qty < 0: raise ValueError()
            except (ValueError, KeyError):
                flash("Enter a valid date, ticket price and quantity.", "error")
                return render_template("event_form.html")
            event = Event(artist_id=current_user.id, title=request.form["title"].strip(),
                description=request.form["description"].strip(), category=request.form.get("category","Other"),
                location=request.form["location"].strip(), starts_at=starts, image_url=request.form.get("image_url","").strip())
            db.session.add(event); db.session.flush()
            db.session.add(TicketType(event_id=event.id, name=request.form.get("ticket_name","Standard"), price=price, quantity=qty))
            db.session.commit()
            flash("Event created.", "success"); return redirect(url_for("dashboard"))
        return render_template("event_form.html")

    @app.route("/artist/events/<int:event_id>/inventory", methods=["POST"])
    @role_required("artist")
    def ticket_inventory(event_id):
        event = db.get_or_404(Event, event_id)
        if event.artist_id != current_user.id: abort(403)
        try:
            t = TicketType(event_id=event.id, name=request.form["name"], price=float(request.form["price"]), quantity=int(request.form["quantity"]))
            if t.price < 0 or t.quantity < 0: raise ValueError()
            db.session.add(t); db.session.commit(); flash("Ticket type added.", "success")
        except (ValueError, KeyError):
            flash("Invalid ticket details.", "error")
        return redirect(url_for("event_detail", event_id=event.id))

    @app.route("/artist/jobs/new", methods=["GET", "POST"])
    @role_required("artist")
    def job_new():
        if request.method == "POST":
            job = Job(artist_id=current_user.id, title=request.form["title"], description=request.form["description"], event_name=request.form.get("event_name",""))
            db.session.add(job); db.session.commit(); flash("Job listing published.", "success")
            return redirect(url_for("dashboard"))
        return render_template("job_form.html")

    @app.route("/jobs")
    def jobs():
        return render_template("jobs.html", jobs=Job.query.filter_by(status="open").order_by(Job.created_at.desc()).all())

    @app.route("/jobs/<int:job_id>/apply", methods=["POST"])
    @role_required("audience", "provider")
    def apply_job(job_id):
        job = db.get_or_404(Job, job_id)
        if Application.query.filter_by(job_id=job.id, applicant_id=current_user.id).first():
            flash("You have already applied.", "info")
        else:
            db.session.add(Application(job_id=job.id, applicant_id=current_user.id, message=request.form.get("message","")))
            db.session.commit(); flash("Application submitted.", "success")
        return redirect(url_for("jobs"))

    @app.route("/applications/<int:application_id>/<status>", methods=["POST"])
    @role_required("artist")
    def application_status(application_id, status):
        application = db.get_or_404(Application, application_id)
        if application.job.artist_id != current_user.id or status not in ("accepted","rejected"): abort(403)
        application.status = status; db.session.commit()
        flash("Application updated.", "success"); return redirect(url_for("dashboard"))

    @app.route("/merchandise/new/<int:event_id>", methods=["POST"])
    @role_required("artist")
    def merch_new(event_id):
        event = db.get_or_404(Event, event_id)
        if event.artist_id != current_user.id: abort(403)
        try:
            item = Merchandise(event_id=event.id, name=request.form["name"], description=request.form.get("description",""), price=float(request.form["price"]), stock=int(request.form["stock"]))
            if item.price < 0 or item.stock < 0: raise ValueError()
            db.session.add(item); db.session.commit(); flash("Merchandise added.", "success")
        except (ValueError, KeyError): flash("Invalid merchandise details.", "error")
        return redirect(url_for("event_detail", event_id=event.id))

    @app.route("/cart")
    @role_required("audience")
    def cart():
        items = CartItem.query.filter_by(user_id=current_user.id).all()
        details, total = [], 0
        for item in items:
            obj = db.session.get(TicketType if item.item_type == "ticket" else Merchandise, item.item_id)
            if obj:
                unit = obj.price; name = f"{obj.event.title} – {obj.name}" if item.item_type == "ticket" else obj.name
                details.append((item, name, unit)); total += unit * item.quantity
        return render_template("cart.html", details=details, total=total)

    @app.route("/cart/add/<kind>/<int:item_id>", methods=["POST"])
    @role_required("audience")
    def cart_add(kind, item_id):
        if kind not in ("ticket","merch"): abort(404)
        model = TicketType if kind == "ticket" else Merchandise
        obj = db.get_or_404(model, item_id)
        available = obj.quantity - obj.sold if kind == "ticket" else obj.stock
        qty = max(1, min(int(request.form.get("quantity",1)), 10))
        if available < qty:
            flash("Not enough stock available.", "error")
        else:
            existing = CartItem.query.filter_by(user_id=current_user.id,item_type=kind,item_id=item_id).first()
            if existing: existing.quantity = min(existing.quantity + qty, available)
            else: db.session.add(CartItem(user_id=current_user.id,item_type=kind,item_id=item_id,quantity=qty))
            db.session.commit(); flash("Added to cart.", "success")
        return redirect(request.referrer or url_for("events"))

    @app.route("/cart/remove/<int:item_id>", methods=["POST"])
    @role_required("audience")
    def cart_remove(item_id):
        item = db.get_or_404(CartItem, item_id)
        if item.user_id != current_user.id: abort(403)
        db.session.delete(item); db.session.commit(); return redirect(url_for("cart"))

    @app.route("/checkout", methods=["POST"])
    @role_required("audience")
    def checkout():
        items = CartItem.query.filter_by(user_id=current_user.id).all()
        if not items:
            flash("Your cart is empty.", "error"); return redirect(url_for("cart"))
        prepared, total = [], 0
        for ci in items:
            obj = db.session.get(TicketType if ci.item_type == "ticket" else Merchandise, ci.item_id)
            if not obj: continue
            available = obj.quantity - obj.sold if ci.item_type == "ticket" else obj.stock
            if ci.quantity > available:
                flash(f"Insufficient stock for {obj.name}.", "error"); return redirect(url_for("cart"))
            prepared.append((ci,obj)); total += obj.price * ci.quantity
        order = Order(user_id=current_user.id,total=total,status="demo_paid")
        db.session.add(order); db.session.flush()
        for ci,obj in prepared:
            name = f"{obj.event.title} – {obj.name}" if ci.item_type == "ticket" else obj.name
            db.session.add(OrderItem(order_id=order.id,item_type=ci.item_type,item_name=name,quantity=ci.quantity,unit_price=obj.price))
            if ci.item_type == "ticket": obj.sold += ci.quantity
            else: obj.stock -= ci.quantity
            db.session.delete(ci)
        db.session.commit()
        flash("Demo checkout completed. No real payment was taken.", "success")
        return redirect(url_for("dashboard"))

    @app.route("/reviews/<int:event_id>", methods=["POST"])
    @role_required("audience")
    def review(event_id):
        event = db.get_or_404(Event, event_id)
        rating = int(request.form.get("rating",5))
        if not 1 <= rating <= 5: abort(400)
        purchased = Order.query.join(OrderItem).filter(Order.user_id==current_user.id, OrderItem.item_type=="ticket", OrderItem.item_name.like(f"{event.title} – %")).first()
        if not purchased:
            flash("You need a ticket order for this event before reviewing.", "error")
        elif Review.query.filter_by(event_id=event.id,user_id=current_user.id).first():
            flash("You have already reviewed this event.", "info")
        else:
            db.session.add(Review(event_id=event.id,user_id=current_user.id,rating=rating,comment=request.form.get("comment","")))
            db.session.commit(); flash("Review submitted.", "success")
        return redirect(url_for("event_detail", event_id=event.id))

    @app.route("/services")
    def services():
        return render_template("services.html", services=Service.query.filter_by(active=True).all())

    @app.route("/services/new", methods=["GET","POST"])
    @role_required("provider")
    def service_new():
        if request.method == "POST":
            try: price = float(request.form["price"])
            except ValueError: price = -1
            if price < 0:
                flash("Enter a valid price.", "error")
            else:
                s=Service(provider_id=current_user.id,title=request.form["title"],category=request.form.get("category","Other"),description=request.form.get("description",""),price=price,price_unit=request.form.get("price_unit","per event"))
                db.session.add(s); db.session.commit(); flash("Service published.", "success"); return redirect(url_for("dashboard"))
        return render_template("service_form.html")

    @app.route("/services/<int:service_id>/offer", methods=["POST"])
    @role_required("audience","artist","provider")
    def make_offer(service_id):
        service=db.get_or_404(Service,service_id)
        if service.provider_id == current_user.id:
            flash("You cannot make an offer on your own service.", "error")
        else:
            proposed=request.form.get("proposed_price")
            db.session.add(Offer(service_id=service.id,sender_id=current_user.id,message=request.form.get("message",""),proposed_price=float(proposed) if proposed else None))
            db.session.commit(); flash("Offer sent.", "success")
        return redirect(url_for("services"))

    @app.route("/offers/<int:offer_id>/<status>", methods=["POST"])
    @role_required("provider")
    def offer_status(offer_id,status):
        offer=db.get_or_404(Offer,offer_id)
        if offer.service.provider_id != current_user.id or status not in ("accepted","rejected"): abort(403)
        offer.status=status; db.session.commit(); flash("Offer updated.", "success"); return redirect(url_for("dashboard"))

    @app.route("/providers")
    def providers():
        people=User.query.filter_by(role="provider").all()
        return render_template("providers.html", providers=people)

    @app.route("/collaborate/<int:user_id>", methods=["POST"])
    @role_required("provider")
    def collaborate(user_id):
        recipient=db.get_or_404(User,user_id)
        if recipient.role != "provider" or recipient.id == current_user.id: abort(400)
        db.session.add(Collaboration(requester_id=current_user.id,recipient_id=recipient.id,message=request.form.get("message","")))
        db.session.commit(); flash("Collaboration request sent.", "success"); return redirect(url_for("providers"))

    @app.route("/collaborations/<int:collab_id>/<status>", methods=["POST"])
    @role_required("provider")
    def collaboration_status(collab_id,status):
        c=db.get_or_404(Collaboration,collab_id)
        if c.recipient_id != current_user.id or status not in ("accepted","rejected"): abort(403)
        c.status=status; db.session.commit(); flash("Collaboration updated.", "success"); return redirect(url_for("dashboard"))

    @app.route("/profile", methods=["GET","POST"])
    @role_required("audience","artist","provider")
    def profile():
        if request.method == "POST":
            current_user.name=request.form["name"].strip()
            current_user.bio=request.form.get("bio","")
            current_user.location=request.form.get("location","")
            current_user.skills=request.form.get("skills","")
            db.session.commit(); flash("Profile updated.", "success"); return redirect(url_for("profile"))
        return render_template("profile.html")

    @app.errorhandler(403)
    def forbidden(error): return render_template("error.html", code=403, message="You do not have permission to access this page."),403
    @app.errorhandler(404)
    def not_found(error): return render_template("error.html", code=404, message="The page you requested could not be found."),404

    with app.app_context():
        db.create_all()
    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=False)
