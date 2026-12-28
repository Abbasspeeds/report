
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from config import Config
from extensions import db, login_manager, csrf

from models import (
    User,
    Student,
    Teacher,
    Subject,
    TeacherAssignment,
    Grade,
    Classroom
)
import math

# ==================================================
# ساخت برنامه
# ==================================================

app = Flask(__name__)
app.config.from_object(Config)


# ==================================================
# اتصال دیتابیس
# ==================================================

db.init_app(app)
login_manager.init_app(app)

login_manager.login_view = "login"

csrf.init_app(app)


# ==================================================
# شناسایی کاربر
# ==================================================

@login_manager.user_loader
def load_user(user_id):

    return db.session.get(
        User,
        int(user_id)
    )


# ==================================================
# صفحه اصلی
# ==================================================

@app.route("/")
def home():

    return render_template("index.html")


# ==================================================
# ورود مدیر و معلم
# ==================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        if current_user.role == "admin":
            return redirect(url_for("admin_dashboard"))

        if current_user.role == "teacher":
            return redirect(url_for("teacher_dashboard"))

        return "Access Denied", 403

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        )

        password = request.form.get(
            "password", ""
        )

        user = User.query.filter_by(
            username=username
        ).first()

        if user and user.check_password(password):

            if not user.is_active:

                flash("حساب کاربری شما غیرفعال است.")

                return redirect(url_for("login"))

            if user.role == "admin":

                login_user(user)

                flash("مدیر با موفقیت وارد شد.")

                return redirect(
                    url_for("admin_dashboard")
                )

            elif user.role == "teacher":

                teacher = Teacher.query.filter_by(
                    user_id=user.id
                ).first()

                if teacher is None:

                    flash("پروفایل معلم پیدا نشد.")

                    return redirect(url_for("login"))

                login_user(user)

                flash("معلم با موفقیت وارد شد.")

                return redirect(
                    url_for("teacher_dashboard")
                )

            else:

                flash("نقش کاربری معتبر نیست.")

        else:

            flash("نام کاربری یا رمز عبور اشتباه است.")

    return render_template("auth/login.html")


# ==================================================
# داشبورد مدیریت
# ==================================================

@app.route("/admin")
@login_required
def admin_dashboard():

    if current_user.role != "admin":
        return "Access Denied", 403

    return render_template("admin/dashboard.html")


# ==================================================
# داشبورد اختصاصی معلم
# ==================================================

@app.route("/teacher")
@login_required
def teacher_dashboard():

    if current_user.role != "teacher":
        return "Access Denied", 403

    teacher = Teacher.query.filter_by(
        user_id=current_user.id
    ).first()

    if teacher is None:

        flash("پروفایل معلم پیدا نشد.")

        return redirect(url_for("logout"))

    assignments = TeacherAssignment.query.filter_by(
        teacher_id=teacher.id
    ).order_by(
        TeacherAssignment.id.desc()
    ).all()

    return render_template(
        "teacher/dashboard.html",
        teacher=teacher,
        assignments=assignments
    )


# ==================================================
# مدیریت دانش آموزان
# ==================================================

@app.route("/admin/students", methods=["GET", "POST"])
@login_required
def manage_students():

    if current_user.role != "admin":
        return "Access Denied", 403

    if request.method == "POST":

        first_name = request.form.get(
            "first_name", ""
        ).strip()

        last_name = request.form.get(
            "last_name", ""
        ).strip()

        student_number = request.form.get(
            "student_number", ""
        ).strip()

        grade = request.form.get(
            "grade", ""
        ).strip()

        classroom_id = request.form.get(
            "classroom", type=int
        )

        if not all([
            first_name,
            last_name,
            student_number,
            grade,
            classroom_id
        ]):

            flash("لطفاً تمام فیلدها را پر کنید.")

            return redirect(url_for("manage_students"))

        classroom = db.session.get(
            Classroom,
            classroom_id
        )

        if classroom is None:

            flash("کلاس انتخاب‌شده معتبر نیست.")

            return redirect(url_for("manage_students"))

        existing = Student.query.filter_by(
            student_number=student_number
        ).first()

        if existing:

            flash("این شماره دانش‌آموزی قبلاً ثبت شده است.")

            return redirect(url_for("manage_students"))

        student = Student(
            first_name=first_name,
            last_name=last_name,
            student_number=student_number,
            grade=grade,
            legacy_classroom=classroom.name,
            classroom_id=classroom.id
        )

        try:

            print("TEST: STUDENT REGISTRATION STARTED")

            db.session.add(student)
            db.session.commit()

            print("TEST: STUDENT REGISTRATION SUCCESS")

            flash("دانش‌آموز با موفقیت ثبت شد.")

        except Exception as e:

            db.session.rollback()

            app.logger.exception(
                "Student Registration Error"
            )

            flash("خطا در ثبت دانش‌آموز: " + str(e))

        return redirect(url_for("manage_students"))

    students = Student.query.order_by(
        Student.id.desc()
    ).all()

    classrooms = Classroom.query.order_by(
        Classroom.name
    ).all()

    return render_template(
        "admin/students.html",
        students=students,
        classrooms=classrooms
    )


# ==================================================
# ویرایش دانش آموز
# ==================================================

@app.route(
    "/admin/students/edit/<int:student_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_student(student_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    student = db.session.get(
        Student,
        student_id
    )

    if student is None:

        flash("دانش‌آموز پیدا نشد.")

        return redirect(url_for("manage_students"))

    classrooms = Classroom.query.order_by(
        Classroom.name
    ).all()

    if request.method == "POST":

        first_name = request.form.get(
            "first_name", ""
        ).strip()

        last_name = request.form.get(
            "last_name", ""
        ).strip()

        student_number = request.form.get(
            "student_number", ""
        ).strip()

        grade = request.form.get(
            "grade", ""
        ).strip()

        classroom_id = request.form.get(
            "classroom", type=int
        )

        if not all([
            first_name,
            last_name,
            student_number,
            grade,
            classroom_id
        ]):

            flash("لطفاً تمام فیلدها را پر کنید.")

            return redirect(url_for(
                "edit_student",
                student_id=student.id
            ))

        classroom = db.session.get(
            Classroom,
            classroom_id
        )

        if classroom is None:

            flash("کلاس انتخاب‌شده معتبر نیست.")

            return redirect(url_for(
                "edit_student",
                student_id=student.id
            ))

        existing = Student.query.filter(
            Student.student_number == student_number,
            Student.id != student.id
        ).first()

        if existing:

            flash("این شماره دانش‌آموزی قبلاً ثبت شده است.")

            return redirect(url_for(
                "edit_student",
                student_id=student.id
            ))

        student.first_name = first_name
        student.last_name = last_name
        student.student_number = student_number
        student.grade = grade

        student.legacy_classroom = classroom.name
        student.classroom_id = classroom.id

        try:

            db.session.commit()

            flash("اطلاعات دانش‌آموز با موفقیت ویرایش شد.")

        except Exception:

            db.session.rollback()

            app.logger.exception("Student Edit Error")

            flash("خطا در ذخیره تغییرات.")

        return redirect(url_for("manage_students"))

    return render_template(
        "admin/editstudent.html",
        student=student,
        classrooms=classrooms
    )


# ==================================================
# حذف دانش آموز
# ==================================================

@app.route(
    "/admin/students/delete/<int:student_id>",
    methods=["POST"]
)
@login_required
def delete_student(student_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    student = db.session.get(
        Student,
        student_id
    )

    if student is None:

        flash("دانش‌آموز پیدا نشد.")

        return redirect(url_for("manage_students"))

    try:

        db.session.delete(student)
        db.session.commit()

        flash("دانش‌آموز حذف شد.")

    except Exception:

        db.session.rollback()

        flash("خطا در حذف دانش‌آموز.")

    return redirect(url_for("manage_students"))


# ==================================================
# جستجوی دانش آموز
# ==================================================

@app.route(
    "/admin/students/search",
    methods=["GET", "POST"]
)
@login_required
def search_student():

    if current_user.role != "admin":
        return "Access Denied", 403

    student = None

    if request.method == "POST":

        student_number = request.form.get(
            "student_number", ""
        ).strip()

        if not student_number:

            flash("شماره دانش‌آموزی را وارد کنید.")

        else:

            student = Student.query.filter_by(
                student_number=student_number
            ).first()

            if student is None:

                flash("دانش‌آموزی با این شماره پیدا نشد.")

    return render_template(
        "admin/searchstudent.html",
        student=student
    )


# ==================================================
# مدیریت و ثبت معلمان
# ==================================================

@app.route(
    "/admin/teachers",
    methods=["GET", "POST"]
)
@login_required
def manage_teachers():

    if current_user.role != "admin":
        return "Access Denied", 403

    if request.method == "POST":

        first_name = request.form.get(
            "first_name", ""
        ).strip()

        last_name = request.form.get(
            "last_name", ""
        ).strip()

        teacher_number = request.form.get(
            "teacher_number", ""
        ).strip()

        subject = request.form.get(
            "subject", ""
        ).strip()

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        if not all([
            first_name,
            last_name,
            teacher_number,
            subject,
            username,
            password
        ]):

            flash("تمام فیلدها را پر کنید.")

            return redirect(url_for("manage_teachers"))

        if len(password) < 12:

            flash("رمز عبور باید حداقل ۱۲ کاراکتر باشد.")

            return redirect(url_for("manage_teachers"))

        existing_teacher = Teacher.query.filter_by(
            teacher_number=teacher_number
        ).first()

        existing_user = User.query.filter_by(
            username=username
        ).first()

        if existing_teacher or existing_user:

            flash("شماره پرسنلی یا نام کاربری تکراری است.")

            return redirect(url_for("manage_teachers"))

        try:

            user = User(
                username=username,
                role="teacher",
                is_active=True
            )

            user.set_password(password)

            db.session.add(user)
            db.session.flush()

            teacher = Teacher(
                first_name=first_name,
                last_name=last_name,
                teacher_number=teacher_number,
                subject=subject,
                user_id=user.id
            )

            db.session.add(teacher)
            db.session.commit()

            flash("معلم با موفقیت ثبت شد.")

        except Exception:

            db.session.rollback()

            flash("خطا در ثبت معلم.")

        return redirect(url_for("manage_teachers"))

    teachers = Teacher.query.order_by(
        Teacher.id.desc()
    ).all()

    return render_template(
        "admin/teachers.html",
        teachers=teachers
    )


# ==================================================
# ویرایش معلم
# ==================================================

@app.route(
    "/admin/teachers/edit/<int:teacher_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_teacher(teacher_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    teacher = db.session.get(
        Teacher,
        teacher_id
    )

    if teacher is None:

        flash("معلم پیدا نشد.")

        return redirect(url_for("manage_teachers"))

    if request.method == "POST":

        first_name = request.form.get(
            "first_name", ""
        ).strip()

        last_name = request.form.get(
            "last_name", ""
        ).strip()

        teacher_number = request.form.get(
            "teacher_number", ""
        ).strip()

        subject = request.form.get(
            "subject", ""
        ).strip()

        username = request.form.get(
            "username", ""
        ).strip()

        if not all([
            first_name,
            last_name,
            teacher_number,
            subject,
            username
        ]):

            flash("تمام فیلدها را پر کنید.")

            return redirect(url_for(
                "edit_teacher",
                teacher_id=teacher.id
            ))

        existing_teacher = Teacher.query.filter(
            Teacher.teacher_number == teacher_number,
            Teacher.id != teacher.id
        ).first()

        existing_user = User.query.filter(
            User.username == username,
            User.id != teacher.user_id
        ).first()

        if existing_teacher or existing_user:

            flash("شماره پرسنلی یا نام کاربری تکراری است.")

            return redirect(url_for(
                "edit_teacher",
                teacher_id=teacher.id
            ))

        teacher.first_name = first_name
        teacher.last_name = last_name
        teacher.teacher_number = teacher_number
        teacher.subject = subject
        teacher.user.username = username

        try:

            db.session.commit()

            flash("اطلاعات معلم با موفقیت ویرایش شد.")

        except Exception:

            db.session.rollback()

            flash("خطا در ویرایش اطلاعات معلم.")

        return redirect(url_for("manage_teachers"))

    return render_template(
        "admin/editteacher.html",
        teacher=teacher
    )


# ==================================================
# حذف معلم
# ==================================================

@app.route(
    "/admin/teachers/delete/<int:teacher_id>",
    methods=["POST"]
)
@login_required
def delete_teacher(teacher_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    teacher = db.session.get(
        Teacher,
        teacher_id
    )

    if teacher is None:

        flash("معلم پیدا نشد.")

        return redirect(url_for("manage_teachers"))

    user = teacher.user

    try:

        db.session.delete(teacher)

        if user is not None:
            db.session.delete(user)

        db.session.commit()

        flash("معلم با موفقیت حذف شد.")

    except Exception:

        db.session.rollback()

        flash("خطا در حذف معلم.")

    return redirect(url_for("manage_teachers"))


# ==================================================
# مدیریت درس ها
# ==================================================

@app.route(
    "/admin/subjects",
    methods=["GET", "POST"]
)
@login_required
def manage_subjects():

    if current_user.role != "admin":
        return "Access Denied", 403

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        if not name:

            flash("نام درس را وارد کنید.")

            return redirect(url_for("manage_subjects"))

        existing = Subject.query.filter_by(
            name=name
        ).first()

        if existing:

            flash("این درس قبلاً ثبت شده است.")

            return redirect(url_for("manage_subjects"))

        try:

            subject = Subject(
                name=name,
                grade="همه"
            )

            db.session.add(subject)
            db.session.commit()

            flash("درس با موفقیت ثبت شد.")

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Subject Registration Error"
            )

            flash("خطا در ثبت درس.")

        return redirect(url_for("manage_subjects"))

    subjects = Subject.query.order_by(
        Subject.id.desc()
    ).all()

    return render_template(
        "admin/subjects.html",
        subjects=subjects
    )


# ==================================================
# ویرایش درس
# ==================================================

@app.route(
    "/admin/subjects/edit/<int:subject_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_subject(subject_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    subject = db.session.get(
        Subject,
        subject_id
    )

    if subject is None:

        flash("درس پیدا نشد.")

        return redirect(url_for("manage_subjects"))

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        if not name:

            flash("نام درس را وارد کنید.")

            return redirect(url_for(
                "edit_subject",
                subject_id=subject.id
            ))

        existing = Subject.query.filter(
            Subject.name == name,
            Subject.id != subject.id
        ).first()

        if existing:

            flash("این نام درس قبلاً ثبت شده است.")

            return redirect(url_for(
                "edit_subject",
                subject_id=subject.id
            ))

        try:

            subject.name = name

            db.session.commit()

            flash("نام درس با موفقیت ویرایش شد.")

        except Exception:

            db.session.rollback()

            app.logger.exception("Subject Edit Error")

            flash("خطا در ویرایش درس.")

        return redirect(url_for("manage_subjects"))

    return render_template(
        "admin/edit_subject.html",
        subject=subject
    )


# ==================================================
# حذف درس
# ==================================================

@app.route(
    "/admin/subjects/delete/<int:subject_id>",
    methods=["POST"]
)
@login_required
def delete_subject(subject_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    subject = db.session.get(
        Subject,
        subject_id
    )

    if subject is None:

        flash("درس پیدا نشد.")

        return redirect(url_for("manage_subjects"))

    linked_assignment = TeacherAssignment.query.filter_by(
        subject_id=subject.id
    ).first()

    if linked_assignment:

        flash(
            "این درس به تخصیص معلم متصل است. "
            "ابتدا تخصیص‌های آن را حذف کنید."
        )

        return redirect(url_for("manage_subjects"))

    try:

        db.session.delete(subject)
        db.session.commit()

        flash("درس با موفقیت حذف شد.")

    except Exception:

        db.session.rollback()

        app.logger.exception("Subject Delete Error")

        flash("خطا در حذف درس.")

    return redirect(url_for("manage_subjects"))


# ==================================================
# مدیریت کلاس ها
# ==================================================

def get_class_grade_from_name(class_name):

    grade_map = {
        "7": "هفتم",
        "8": "هشتم",
        "9": "نهم"
    }

    return grade_map.get(
        class_name[0],
        "نامشخص"
    )


@app.route(
    "/admin/classrooms",
    methods=["GET", "POST"]
)
@login_required
def manage_classrooms():

    if current_user.role != "admin":
        return "Access Denied", 403

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        if not name:

            flash("نام کلاس را وارد کنید.")

            return redirect(url_for("manage_classrooms"))

        if not name.isdigit():

            flash(
                "نام کلاس باید مانند 702 یا 901 "
                "و فقط شامل عدد باشد."
            )

            return redirect(url_for("manage_classrooms"))

        existing = Classroom.query.filter_by(
            name=name
        ).first()

        if existing:

            flash("این کلاس قبلاً ثبت شده است.")

            return redirect(url_for("manage_classrooms"))

        try:

            classroom = Classroom(
                name=name,
                grade=get_class_grade_from_name(name)
            )

            db.session.add(classroom)
            db.session.commit()

            flash("کلاس با موفقیت ثبت شد.")

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Classroom Registration Error"
            )

            flash("خطا در ثبت کلاس.")

        return redirect(url_for("manage_classrooms"))

    classrooms = Classroom.query.order_by(
        Classroom.name
    ).all()

    return render_template(
        "admin/classrooms.html",
        classrooms=classrooms
    )


# ==================================================
# ویرایش کلاس
# ==================================================

@app.route(
    "/admin/classrooms/edit/<int:classroom_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_classroom(classroom_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    classroom = db.session.get(
        Classroom,
        classroom_id
    )

    if classroom is None:

        flash("کلاس پیدا نشد.")

        return redirect(url_for("manage_classrooms"))

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        if not name or not name.isdigit():

            flash(
                "نام کلاس باید مانند 702 یا 901 "
                "و فقط شامل عدد باشد."
            )

            return redirect(url_for(
                "edit_classroom",
                classroom_id=classroom.id
            ))

        existing = Classroom.query.filter(
            Classroom.name == name,
            Classroom.id != classroom.id
        ).first()

        if existing:

            flash("این نام کلاس قبلاً ثبت شده است.")

            return redirect(url_for(
                "edit_classroom",
                classroom_id=classroom.id
            ))

        try:

            classroom.name = name

            classroom.grade = get_class_grade_from_name(name)

            for student in classroom.students:
                student.legacy_classroom = name

            db.session.commit()

            flash("کلاس با موفقیت ویرایش شد.")

        except Exception:

            db.session.rollback()

            app.logger.exception("Classroom Edit Error")

            flash("خطا در ویرایش کلاس.")

        return redirect(url_for("manage_classrooms"))

    return render_template(
        "admin/edit_classroom.html",
        classroom=classroom
    )


# ==================================================
# حذف کلاس
# ==================================================

@app.route(
    "/admin/classrooms/delete/<int:classroom_id>",
    methods=["POST"]
)
@login_required
def delete_classroom(classroom_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    classroom = db.session.get(
        Classroom,
        classroom_id
    )

    if classroom is None:

        flash("کلاس پیدا نشد.")

        return redirect(url_for("manage_classrooms"))

    if classroom.students:

        flash(
            "این کلاس دانش‌آموز دارد. "
            "ابتدا دانش‌آموزان آن را به کلاس دیگری منتقل کنید."
        )

        return redirect(url_for("manage_classrooms"))

    if classroom.assignments:

        flash(
            "این کلاس تخصیص معلم دارد. "
            "ابتدا تخصیص‌های آن را حذف کنید."
        )

        return redirect(url_for("manage_classrooms"))

    try:

        db.session.delete(classroom)
        db.session.commit()

        flash("کلاس با موفقیت حذف شد.")

    except Exception:

        db.session.rollback()

        app.logger.exception("Classroom Delete Error")

        flash("خطا در حذف کلاس.")

    return redirect(url_for("manage_classrooms"))


# ==================================================
# مدیریت تخصیص معلمان به درس و کلاس
# ==================================================

@app.route(
    "/admin/assignments",
    methods=["GET", "POST"]
)
@login_required
def manage_assignments():

    if current_user.role != "admin":
        return "Access Denied", 403

    if request.method == "POST":

        teacher_id = request.form.get(
            "teacher_id",
            type=int
        )

        subject_id = request.form.get(
            "subject_id",
            type=int
        )

        selected_classroom_ids = list(dict.fromkeys(
            request.form.getlist("classrooms")
        ))

        try:

            selected_classroom_ids = [
                int(classroom_id)
                for classroom_id in selected_classroom_ids
            ]

        except (ValueError, TypeError):

            flash("شناسه کلاس نامعتبر است.")

            return redirect(url_for("manage_assignments"))

        if not teacher_id or not subject_id or not selected_classroom_ids:

            flash(
                "لطفاً معلم، درس و حداقل یک کلاس انتخاب کنید."
            )

            return redirect(url_for("manage_assignments"))

        teacher = db.session.get(
            Teacher,
            teacher_id
        )

        subject = db.session.get(
            Subject,
            subject_id
        )

        if teacher is None or subject is None:

            flash("معلم یا درس انتخاب‌شده معتبر نیست.")

            return redirect(url_for("manage_assignments"))

        classrooms = Classroom.query.filter(
            Classroom.id.in_(selected_classroom_ids)
        ).all()

        if len(classrooms) != len(selected_classroom_ids):

            flash("یک یا چند کلاس انتخاب‌شده معتبر نیستند.")

            return redirect(url_for("manage_assignments"))

        added_count = 0
        duplicate_count = 0

        try:

            for classroom in classrooms:

                existing = TeacherAssignment.query.filter_by(
                    teacher_id=teacher_id,
                    subject_id=subject_id,
                    classroom_id=classroom.id
                ).first()

                if existing:

                    duplicate_count += 1

                    continue

                assignment = TeacherAssignment(
                    teacher_id=teacher_id,
                    subject_id=subject_id,
                    classroom_id=classroom.id
                )

                db.session.add(assignment)

                added_count += 1

            db.session.commit()

            if added_count:

                flash(
                    f"{added_count} تخصیص با موفقیت ثبت شد."
                )

            if duplicate_count:

                flash(
                    f"{duplicate_count} تخصیص تکراری نادیده گرفته شد."
                )

            if added_count == 0 and duplicate_count == 0:

                flash("هیچ تخصیصی ثبت نشد.")

        except Exception as e:

            db.session.rollback()

            app.logger.exception("Assignment Error")

            flash(
                f"خطا در ثبت تخصیص‌ها: {str(e)}"
            )

        return redirect(url_for("manage_assignments"))

    teachers = Teacher.query.order_by(
        Teacher.first_name
    ).all()

    subjects = Subject.query.order_by(
        Subject.name
    ).all()

    classrooms = Classroom.query.order_by(
        Classroom.name
    ).all()

    assignments = TeacherAssignment.query.order_by(
        TeacherAssignment.id.desc()
    ).all()

    return render_template(
        "admin/assignments.html",
        teachers=teachers,
        subjects=subjects,
        classrooms=classrooms,
        assignments=assignments
    )


# ==================================================
# پروفایل اختصاصی معلم
# ==================================================

@app.route(
    "/admin/teachers/profile/<int:teacher_id>"
)
@login_required
def teacher_profile(teacher_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    teacher = db.session.get(
        Teacher,
        teacher_id
    )

    if teacher is None:

        flash("معلم پیدا نشد.")

        return redirect(url_for("manage_teachers"))

    assignments = TeacherAssignment.query.filter_by(
        teacher_id=teacher.id
    ).all()

    return render_template(
        "admin/teacher_profile.html",
        teacher=teacher,
        assignments=assignments
    )


# ==================================================
# حذف تخصیص معلم
# ==================================================

@app.route(
    "/admin/assignments/delete/<int:assignment_id>",
    methods=["POST"]
)
@login_required
def delete_assignment(assignment_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    assignment = db.session.get(
        TeacherAssignment,
        assignment_id
    )

    if assignment is None:

        flash("تخصیص موردنظر پیدا نشد.")

        return redirect(url_for("manage_assignments"))

    try:

        db.session.delete(assignment)
        db.session.commit()

        flash("تخصیص با موفقیت حذف شد.")

    except Exception:

        db.session.rollback()

        flash("خطا در حذف تخصیص.")

    return redirect(url_for("manage_assignments"))



# ==================================================
# مدیریت و ثبت نمرات
# ==================================================

EXAM_TYPES = [
    "مستمر",
    "میان‌ترم",
    "پایانی",
    "شفاهی",
    "عملی"
]


@app.route(
    "/admin/grades",
    methods=["GET", "POST"]
)
@login_required
def manage_grades():

    if current_user.role != "admin":
        return "Access Denied", 403

    assignments = TeacherAssignment.query.order_by(
        TeacherAssignment.id.desc()
    ).all()

    if request.method == "POST":

        assignment_id = request.form.get(
            "assignment_id",
            type=int
        )

        exam_type = request.form.get(
            "exam_type",
            ""
        )

        assignment = db.session.get(
            TeacherAssignment,
            assignment_id
        ) if assignment_id else None

        if assignment is None:

            flash("تخصیص انتخاب‌شده معتبر نیست.")

            return redirect(url_for("manage_grades"))

        if assignment.grades:

            flash(
                "این تخصیص دارای نمره است. "
                "ابتدا نمرات مربوط به آن را حذف کنید."
            )

            return redirect(url_for("manage_assignments"))

        if exam_type not in EXAM_TYPES:

            flash("نوع آزمون انتخاب‌شده معتبر نیست.")

            return redirect(url_for("manage_grades"))

        students = Student.query.filter_by(
            classroom_id=assignment.classroom_id
        ).order_by(
            Student.last_name,
            Student.first_name
        ).all()

        submitted_scores = []

        # ابتدا تمام نمرات را بررسی می‌کنیم
        for student in students:

            score_text = request.form.get(
                f"score_{student.id}",
                ""
            ).strip()

            # نمره خالی یعنی بدون تغییر
            if not score_text:
                continue

            try:

                score = float(score_text)

            except ValueError:

                flash(
                    f"نمره دانش‌آموز "
                    f"{student.first_name} {student.last_name} "
                    f"معتبر نیست."
                )

                return redirect(url_for(
                    "manage_grades",
                    assignment_id=assignment.id,
                    exam_type=exam_type
                ))

            if not math.isfinite(score) or not 0 <= score <= 20:

                flash(
                    f"نمره دانش‌آموز "
                    f"{student.first_name} {student.last_name} "
                    f"باید بین ۰ تا ۲۰ باشد."
                )

                return redirect(url_for(
                    "manage_grades",
                    assignment_id=assignment.id,
                    exam_type=exam_type
                ))

            submitted_scores.append(
                (student, score)
            )

        if not submitted_scores:

            flash("هیچ نمره‌ای وارد نشده است.")

            return redirect(url_for(
                "manage_grades",
                assignment_id=assignment.id,
                exam_type=exam_type
            ))

        try:

            # ثبت یا ویرایش نمرات
            for student, score in submitted_scores:

                grade = Grade.query.filter_by(
                    student_id=student.id,
                    assignment_id=assignment.id,
                    exam_type=exam_type
                ).first()

                if grade:

                    # ویرایش نمره قبلی
                    grade.score = score

                else:

                    # ثبت نمره جدید
                    new_grade = Grade(
                        student_id=student.id,
                        assignment_id=assignment.id,
                        score=score,
                        exam_type=exam_type
                    )

                    db.session.add(new_grade)

            db.session.commit()

            flash(
                f"{len(submitted_scores)} نمره "
                "با موفقیت ثبت یا ویرایش شد."
            )

        except Exception:

            db.session.rollback()

            app.logger.exception("Grade Registration Error")

            flash("خطا در ثبت نمرات.")

        return redirect(url_for(
            "manage_grades",
            assignment_id=assignment.id,
            exam_type=exam_type
        ))
    

    # ==================================================
    # نمایش اطلاعات
    # ==================================================

    selected_assignment_id = request.args.get(
        "assignment_id",
        type=int
    )

    selected_exam_type = request.args.get(
        "exam_type",
        ""
    )

    selected_assignment = None
    students = []
    grades_by_student = {}

    if selected_assignment_id:

        selected_assignment = db.session.get(
            TeacherAssignment,
            selected_assignment_id
        )

    if (
        selected_assignment
        and selected_exam_type in EXAM_TYPES
    ):

        students = Student.query.filter_by(
            classroom_id=selected_assignment.classroom_id
        ).order_by(
            Student.last_name,
            Student.first_name
        ).all()

        existing_grades = Grade.query.filter_by(
            assignment_id=selected_assignment.id,
            exam_type=selected_exam_type
        ).all()

        for grade in existing_grades:

            grades_by_student[grade.student_id] = grade

    return render_template(
        "admin/grades.html",
        assignments=assignments,
        exam_types=EXAM_TYPES,
        selected_assignment=selected_assignment,
        selected_assignment_id=selected_assignment_id,
        selected_exam_type=selected_exam_type,
        students=students,
        grades_by_student=grades_by_student
    )


# ==================================================
# حذف نمره
# ==================================================

@app.route(
    "/admin/grades/delete/<int:grade_id>",
    methods=["POST"]
)
@login_required
def delete_grade(grade_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    grade = db.session.get(
        Grade,
        grade_id
    )

    if grade is None:

        flash("نمره موردنظر پیدا نشد.")

        return redirect(url_for("manage_grades"))

    assignment_id = grade.assignment_id
    exam_type = grade.exam_type

    try:

        db.session.delete(grade)
        db.session.commit()

        flash("نمره با موفقیت حذف شد.")

    except Exception:

        db.session.rollback()

        app.logger.exception("Grade Delete Error")

        flash("خطا در حذف نمره.")

    return redirect(url_for(
        "manage_grades",
        assignment_id=assignment_id,
        exam_type=exam_type
    ))



# ==================================================
# خروج از حساب
# ==================================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("با موفقیت خارج شدید.")

    return redirect(url_for("login"))


# ==================================================
# ساخت جدول ها
# ==================================================

with app.app_context():

    db.create_all()


# ==================================================
# اجرای برنامه
# ==================================================

if __name__ == "__main__":

    app.run(debug=True)
