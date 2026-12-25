from flask import Flask, request, jsonify, render_template, session, redirect, flash, abort
import json
import os
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Challenge, Submission, ParentChild, LinkCode
from datetime import datetime, timedelta
import secrets
from ast_integration import analyze_blockly
from flask_caching import Cache

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or os.urandom(32)

app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
app.config['CACHE_TYPE'] = 'SimpleCache'
app.config['CACHE_DEFAULT_TIMEOUT'] = 3600
cache = Cache(app)

with app.app_context():
    db.create_all()

    try:
        uri = app.config.get('SQLALCHEMY_DATABASE_URI')
        db_abs_path = None
        if isinstance(uri, str) and uri.startswith('sqlite:///'):
            rel = uri.replace('sqlite:///', '', 1)
            db_abs_path = os.path.abspath(rel)
        before_count = Challenge.query.count()
        samples = [
                {
                    'title': 'التحدي 1: اطبع Hello خمس مرات',
                    'description': 'اطبع كلمة Hello خمس مرات باستخدام حلقة while وعدّاد.',
                    'required_blocks': ['init_variable', 'while_loop', 'print_text', 'increment'],
                    'concept': 'loop',
                    'difficulty': 'easy'
                },
                {
                    'title': 'التحدي 2: عدّ من 1 إلى 5',
                    'description': 'اكتب برنامجًا يطبع الأعداد من 1 إلى 5 باستخدام while.',
                    'required_blocks': ['init_variable', 'while_loop', 'print_text', 'increment', 'compare'],
                    'concept': 'loop',
                    'difficulty': 'easy'
                },
                {
                    'title': 'التحدي 3: إذا كان العدد أكبر من 10',
                    'description': 'إذا كان العدد أكبر من 10 اطبع "Big" وإلا اطبع "Small".',
                    'required_blocks': ['init_variable', 'if_condition', 'compare', 'print_text'],
                    'concept': 'condition',
                    'difficulty': 'easy'
                },
                {
                    'title': 'التحدي 4: اطبع مجموع عددين',
                    'description': 'احسب مجموع عددين ثم اطبع الناتج.',
                    'required_blocks': ['init_variable', 'add_subtract', 'print_text', 'number_value'],
                    'concept': 'math',
                    'difficulty': 'easy'
                },
                {
                    'title': 'التحدي 5: اطبع كلمة مكررة',
                    'description': 'اطبع كلمة "Hi" ثلاث مرات باستخدام while.',
                    'required_blocks': ['init_variable', 'while_loop', 'print_text', 'increment', 'text_value'],
                    'concept': 'loop',
                    'difficulty': 'easy'
                },
                {
                    'title': 'التحدي 6: هل العدد زوجي؟',
                    'description': 'تحقق إن كان العدد زوجيًا (باقي القسمة على 2 يساوي 0) ثم اطبع النتيجة.',
                    'required_blocks': ['init_variable', 'if_condition', 'compare', 'add_subtract', 'print_text', 'number_value'],
                    'concept': 'condition',
                    'difficulty': 'medium'
                },
                {
                    'title': 'التحدي 7: أنشئ قائمة واطبع طولها',
                    'description': 'أنشئ قائمة فيها 3 عناصر ثم اطبع طول القائمة.',
                    'required_blocks': ['list_create', 'list_length', 'print_text'],
                    'concept': 'lists',
                    'difficulty': 'medium'
                },
                {
                    'title': 'التحدي 8: اطبع أول عنصر من قائمة',
                    'description': 'أنشئ قائمة ثم اطبع أول عنصر فيها.',
                    'required_blocks': ['list_create', 'list_get', 'print_text'],
                    'concept': 'lists',
                    'difficulty': 'medium'
                },
                {
                    'title': 'التحدي 9: غيّر قيمة متغير',
                    'description': 'أنشئ متغيرًا بقيمة 0 ثم زِده بمقدار 1 مرتين ثم اطبع القيمة النهائية.',
                    'required_blocks': ['init_variable', 'increment', 'print_text', 'number_value'],
                    'concept': 'variables',
                    'difficulty': 'medium'
                },
                {
                    'title': 'التحدي 10: عدّ تنازليًا',
                    'description': 'اطبع الأعداد من 5 إلى 1 باستخدام while (تنازلي).',
                    'required_blocks': ['init_variable', 'while_loop', 'print_text', 'add_subtract', 'compare', 'number_value'],
                    'concept': 'loop',
                    'difficulty': 'hard'
                }
            ]

        added = 0
        for s in samples:
            exists = Challenge.query.filter_by(title=s['title']).first()
            if exists:
                continue
            db.session.add(Challenge(
                title=s['title'],
                description=s['description'],
                required_blocks=json.dumps(s['required_blocks'], ensure_ascii=False),
                concept=s.get('concept'),
                difficulty=s.get('difficulty'),
                json_template='{}'
            ))
            added += 1
        if added:
            db.session.commit()
            cache.clear()
        after_count = Challenge.query.count()

    except Exception:

        db.session.rollback()


@app.after_request
def add_no_cache_headers(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/api')
def api_home():
    return jsonify({"message": "Welcome to Smart Platform API"})


@app.route('/login', methods=['GET'])
def login_page():
    return render_template('login.html')


@app.route('/register', methods=['GET'])
def register_page():
    return render_template('register.html')


@app.route('/challenges_ui', methods=['GET'])
def challenges_page():
    return render_template('challenges.html')


@app.route('/challenge', methods=['GET'])
def challenge_page():
    return render_template('challenge.html')


@app.route('/teacher', methods=['GET'])
def teacher_page():
    return render_template('teacher.html')

@app.route('/parent', methods=['GET'])
def parent_page():
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    user = User.query.get(user_id)

    if not user or user.role != 'parent':
        abort(403)

    return render_template('parent.html')


@app.route('/student/link-code', methods=['POST'])
def generate_link_code():
    user = db.session.get(User, session.get('user_id'))

    if not user or user.role != 'student':
        return jsonify({'error': 'غير مسموح'}), 403

    if request.headers.get('X-CSRF-Token') != session.get('csrf_token'):
        return jsonify({'error': 'طلب غير صالح'}), 403

    LinkCode.query.filter_by(
        child_id=user.id, used=False
    ).update({'used': True})

    while True:
        code = str(secrets.randbelow(900000) + 100000)
        if not LinkCode.query.filter_by(code=code).first():
            break

    link = LinkCode(
        child_id=user.id,
        code=code,
        expires_at=datetime.utcnow() + timedelta(minutes=10)
    )

    db.session.add(link)
    db.session.commit()

    return jsonify({'code': code})


@app.route('/parent/link-child', methods=['POST'])
def link_child():
    user_id = session.get('user_id')
    user = db.session.get(User, user_id) if user_id else None

    if not user or user.role != 'parent':
        return jsonify({'error': 'غير مسموح'}), 403

    token = session.get('csrf_token')
    if not token or request.headers.get('X-CSRF-Token') != token:
        return jsonify({'error': 'طلب غير صالح'}), 403

    data = request.get_json(silent=True) or {}
    code = str(data.get('code', '')).strip()

    if len(code) != 6 or not code.isascii() or not code.isdigit():
        return jsonify({'error': 'رمز غير صالح'}), 400

    link = LinkCode.query.filter_by(
        code=code, used=False
    ).first()

    if not link or link.expires_at <= datetime.utcnow():
        return jsonify({'error': 'الرمز خاطئ أو منتهي الصلاحية'}), 400

    child = db.session.get(User, link.child_id)

    if not child or child.role != 'student':
        return jsonify({'error': 'الطالب غير موجود'}), 404

    existing = ParentChild.query.filter_by(
        parent_id=user.id,
        child_id=child.id
    ).first()

    if existing:
        return jsonify({'error': 'الطفل مرتبط بحسابك مسبقاً'}), 400

    claimed = LinkCode.query.filter_by(
        id=link.id, used=False
    ).update({'used': True})

    if claimed != 1:
        db.session.rollback()
        return jsonify({'error': 'الرمز مستخدم'}), 400

    relation = ParentChild(
        parent_id=user.id,
        child_id=child.id
    )

    db.session.add(relation)
    db.session.commit()

    return jsonify({'message': 'تم ربط الطفل بنجاح'})

@app.route('/parent/children', methods=['GET'])
def parent_children():
    user_id = session.get('user_id')
    user = db.session.get(User, user_id) if user_id else None

    if not user or user.role != 'parent':
        return jsonify({'error': 'غير مسموح'}), 403

    relations = ParentChild.query.filter_by(
        parent_id=user.id
    ).all()

    total = Challenge.query.count()
    children = []

    for relation in relations:
        child = db.session.get(User, relation.child_id)

        if not child or child.role != 'student':
            continue

        submissions = Submission.query.filter_by(
            student_id=child.id
        ).all()

        solved_ids = {
            s.challenge_id for s in submissions
            if s.result == 'success'
        }

        solved = Challenge.query.filter(
            Challenge.id.in_(solved_ids)
        ).all()

        children.append({
            'username': child.username,
            'total': total,
            'solved': len(solved),
            'remaining': total - len(solved),
            'attempts': len(submissions),
            'progress': round(len(solved) / total * 100, 1)
            if total else 0,
            'challenges': [c.title for c in solved]
        })

    return jsonify(children)



@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    role = data.get('role', 'student')
    if role not in ['student', 'teacher', 'parent']:
        return jsonify({'error': 'الدور غير مسموح'}), 403

    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already exists'}), 409

    hashed_password = generate_password_hash(password)
    new_user = User(username=username, password=hashed_password, role=role)
    db.session.add(new_user)
    db.session.commit()
    cache.clear()

    return jsonify({'message': f'User {username} registered as {role} successfully!'}), 201


@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    user = User.query.filter_by(username=username).first()

    if not user or not check_password_hash(user.password, password):
        return jsonify({'error': 'Invalid username or password'}), 401
    session.clear()
    session['user_id'] = user.id
    session['csrf_token'] = os.urandom(32).hex()

    return jsonify({'message': f'Welcome back, {username}!', 'role': user.role}), 200


def check_role(user_role, allowed_roles):
    if user_role not in allowed_roles and user_role != 'admin':
        return False
    return True


def get_user_from_payload(data):
    username = None
    if isinstance(data, dict):
        username = data.get('username')
    if not username:
        return None
    return User.query.filter_by(username=username).first()

@app.route('/add_challenge', methods=['POST'])
def add_challenge():
    data = request.get_json() or {}

    user = get_user_from_payload(data)

    if not user:
        return jsonify({'error': 'User not found'}), 404

    if not check_role(user.role, ['teacher']):
        return jsonify({'error': 'Access denied'}), 403

    title = data.get('title')

    description = data.get('description')
    required_blocks = data.get('required_blocks')
    concept = data.get('concept', 'loop')
    difficulty = data.get('difficulty', 'easy')
    json_template = data.get('json_template', '{}')

    if not title or required_blocks is None:
        return jsonify({'error': 'Title and required_blocks are required'}), 400

    if isinstance(required_blocks, list):
        required_blocks = json.dumps(required_blocks, ensure_ascii=False)

    new_challenge = Challenge(
        title=title,
        description=description,
        required_blocks=required_blocks,
        concept=concept,
        difficulty=difficulty,
        json_template=json_template
    )
    db.session.add(new_challenge)
    db.session.commit()
    cache.clear()

    return jsonify({'message': f'Challenge "{title}" added successfully!'}), 201

@app.route('/challenges', methods=['GET'])
@cache.cached(timeout=3600)
def get_challenges():
    challenges = Challenge.query.all()
    return jsonify([
        {
            'id': c.id,
            'title': c.title,
            'concept': c.concept,
            'difficulty': c.difficulty
        } for c in challenges
    ])


@app.route('/challenges/<int:challenge_id>', methods=['GET'])
@cache.cached(timeout=60)
def get_challenge(challenge_id):
    c = Challenge.query.get_or_404(challenge_id)
    return jsonify({
        'id': c.id,
        'title': c.title,
        'description': c.description,
        'required_blocks': c.required_blocks,
        'concept': c.concept,
        'difficulty': c.difficulty,
        'json_template': c.json_template
    })


@app.route('/challenges/<int:challenge_id>', methods=['PUT'])
def update_challenge(challenge_id):
    data = request.get_json()
    username = data.get('username')
    user = User.query.filter_by(username=username).first()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    if not check_role(user.role, ['teacher']):
        return jsonify({'error': 'Access denied'}), 403

    c = Challenge.query.get_or_404(challenge_id)
    c.title = data.get('title', c.title)
    c.description = data.get('description', c.description)
    c.concept = data.get('concept', c.concept)
    c.difficulty = data.get('difficulty', c.difficulty)
    db.session.commit()
    cache.clear()

    return jsonify({'message': f'Challenge {c.id} updated successfully!'})


@app.route('/challenges/<int:challenge_id>', methods=['DELETE'])
def delete_challenge(challenge_id):
    data = request.get_json()
    username = data.get('username')
    user = User.query.filter_by(username=username).first()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    if not check_role(user.role, ['teacher']):
        return jsonify({'error': 'Access denied'}), 403

    c = Challenge.query.get_or_404(challenge_id)
    db.session.delete(c)
    db.session.commit()
    cache.clear()
    return jsonify({'message': f'Challenge {c.title} deleted successfully!'})


@app.route('/challenges/<int:challenge_id>/export', methods=['GET'])
def export_challenge(challenge_id):
    c = Challenge.query.get_or_404(challenge_id)
    return jsonify({
        'challenge': {
            'title': c.title,
            'description': c.description,
            'required_blocks': c.required_blocks,
            'concept': c.concept,
            'difficulty': c.difficulty,
            'json_template': c.json_template
        },
    })


@app.route('/challenges/<int:challenge_id>/copy', methods=['POST'])
def copy_challenge(challenge_id):
    data = request.get_json() or {}
    user = get_user_from_payload(data)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    if not check_role(user.role, ['teacher']):
        return jsonify({'error': 'Access denied'}), 403

    c = Challenge.query.get_or_404(challenge_id)
    new_c = Challenge(
        title=f"{c.title} (Copy)",
        description=c.description,
        required_blocks=c.required_blocks,
        concept=c.concept,
        difficulty=c.difficulty,
        json_template=c.json_template,
        created_by=user.id
    )
    db.session.add(new_c)
    db.session.flush()

    db.session.commit()
    cache.clear()
    return jsonify({'message': 'Challenge copied successfully!', 'new_challenge_id': new_c.id}), 201


@app.route('/import_challenge', methods=['POST'])
def import_challenge():
    data = request.get_json() or {}
    user = get_user_from_payload(data)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    if not check_role(user.role, ['teacher']):
        return jsonify({'error': 'Access denied'}), 403

    challenge_data = data.get('challenge') or {}
    if not challenge_data.get('title') or not challenge_data.get('required_blocks'):
        return jsonify({'error': 'challenge.title and challenge.required_blocks are required'}), 400

    c = Challenge(
        title=challenge_data.get('title'),
        description=challenge_data.get('description', ''),
        required_blocks=challenge_data.get('required_blocks'),
        concept=challenge_data.get('concept', 'loop'),
        difficulty=challenge_data.get('difficulty', 'easy'),
        json_template=challenge_data.get('json_template', '{"blocks": []}'),
        created_by=user.id
    )
    db.session.add(c)
    db.session.flush()

    db.session.commit()
    cache.clear()
    return jsonify({'message': 'Challenge imported successfully!', 'challenge_id': c.id}), 201

import json


def evaluate_code(code_json, required_blocks, user=None, challenge=None):
    try:
        data = json.loads(code_json)

        if isinstance(data, dict) and data.get('blockly_xml'):
            import xml.etree.ElementTree as ET

            xml_text = data['blockly_xml']

            if not isinstance(xml_text, str) or len(xml_text) > 200000:
                return "fail", "حجم أو تنسيق حل Blockly غير صالح."

            try:
                root = ET.fromstring(xml_text)
            except ET.ParseError:
                return "fail", "ملف Blockly XML غير صالح."

            submitted_blocks = {
                element.get('type') for element in root.iter()
                if element.tag.rsplit('}', 1)[-1] == 'block'
            }

            if not submitted_blocks:
                return "fail", "الحل فارغ. أضف كتل Blockly أولاً."

            block_mapping = {
                "init_variable": ["variables_set"],
                "if_condition": ["controls_if"],
                "compare": ["logic_compare"],
                "print_text": ["text_print"],
                "while_loop": ["controls_whileUntil"],
                "increment": ["math_change"],
                "add_subtract": ["math_arithmetic"],
                "number_value": ["math_number"],
                "text_value": ["text"],
                "list_create": ["lists_create_with"],
                "list_length": ["lists_length"],
                "list_get": ["lists_getIndex"]
            }

            required = []
            if required_blocks:
                if isinstance(required_blocks, list):
                    required = required_blocks
                elif required_blocks.strip().startswith("["):
                    required = json.loads(required_blocks)
                else:
                    required = required_blocks.split(",")

            required = [str(r).strip() for r in required if str(r).strip()]

            missing = [r for r in required if not any(
                t in submitted_blocks for t in block_mapping.get(r, [r])
            )]

            hints = analyze_blockly(root)

            if missing:
                hints.insert(0, "الكتل المطلوبة الناقصة: " + ", ".join(missing))

            if hints:
                return "fail", "\n".join(hints)

            return "success", (
                "تم اجتياز فحص الكتل البرمجية بنجاح. "
                "لم يتم التحقق من صحة الناتج النهائي."
            )

        blocks = data.get("blocks", [])

        if not blocks:
            return "fail", "الكود فارغ. أضف بعض الكتل البرمجية للبدء."

        submitted_blocks = extract_blocks_recursive(blocks)
        feedback_parts = [f"عدد الكتل المكتشفة: {len(submitted_blocks)}."]
        result = "fail"

        conceptual_feedback = [
            error for error in map(validate_block_logic, blocks) if error
        ]

        if conceptual_feedback:
            feedback_parts.append("تحقق من منطق الكتل:\n- " + "\n- ".join(conceptual_feedback))

        required = []

        if required_blocks:
            required = (
                json.loads(required_blocks) if required_blocks.strip().startswith("[")
                else [b.strip() for b in required_blocks.split(",") if b.strip()]
            )

        if required:
            missing = [r for r in required if r not in submitted_blocks]

            if missing:
                feedback_parts.append("الكود غير مكتمل. ينقصك الكتل: " + ", ".join(missing))
            else:
                feedback_parts.append("✅ استخدمت جميع الكتل المطلوبة بنجاح!")
                result = "success"

        if max(block_depth(b) for b in blocks) > 4:
            feedback_parts.append("الكود معقد قليلاً (عمق التداخل كبير). حاول تبسيط الحل.")

        if user and challenge:
            attempt_count = Submission.query.filter_by(
                student_id=user.id, challenge_id=challenge.id
            ).count()

            if attempt_count == 0:
                feedback_parts.append("🎯 هذه أول محاولة لك! حظًا موفقًا.")
            elif attempt_count == 1:
                feedback_parts.append("📘 محاولة ثانية ممتازة! فكر أكثر في ترتيب الكتل.")
            elif attempt_count == 2:
                feedback_parts.append("💪 أنت تتحسن! بقيت خطوة بسيطة نحو الحل الكامل.")
            else:
                feedback_parts.append("🌟 رائع! إصرارك واضح، استمر بالمحاولة!")

        score = 0

        if required:
            correct_count = len([r for r in required if r in submitted_blocks])
            score = int(correct_count / len(required) * 100)

        feedback_parts.append(f"🔹 النتيجة التقريبية: {score}%")

        if result == "success" and conceptual_feedback:
            result = "partial"
            feedback_parts.append("✔ الحل قريب جدًا من الكمال، فقط أصلح الملاحظات أعلاه.")

        return result, "\n".join(feedback_parts)

    except json.JSONDecodeError as e:
        return "fail", f"خطأ في تنسيق الكود (JSON): {str(e)}"
    except Exception as e:
        return "fail", f"حدث خطأ أثناء تحليل الكود: {str(e)}"


def extract_blocks_recursive(blocks):
    result = []
    for block in blocks:
        result.append(block.get("type"))
        if "body" in block and isinstance(block["body"], list):
            result.extend(extract_blocks_recursive(block["body"]))
    return result


def validate_block_logic(block):
    btype = block.get("type")
    if btype == "if" and "condition" not in block:
        return "كتلة if بدون شرط. أضف شرط المقارنة (مثل > أو ==)."
    if btype == "loop" and not ("iterations" in block or "condition" in block):
        return "كتلة loop بدون عدد تكرار أو شرط خروج."
    if btype == "print" and "text" not in block:
        return "كتلة print بدون نص للطباعة."
    if btype == "variable" and "name" not in block:
        return "كتلة variable بدون اسم متغير."
    return None


def block_depth(block):
    if "body" not in block or not block["body"]:
        return 1
    return 1 + max(block_depth(b) for b in block["body"])


@app.route('/submissions/<username>', methods=['GET'])
def get_submissions(username):
    user = User.query.filter_by(username=username).first()
    if not user:
        return jsonify({'error': 'User not found'}), 404

    submissions = Submission.query.filter_by(student_id=user.id).all()
    if not submissions:
        return jsonify({'message': 'No submissions found for this student.'}), 200

    return jsonify([
        {
            'id': s.id,
            'challenge_id': s.challenge_id,
            'result': s.result,
            'feedback_text': s.feedback_text
        } for s in submissions
    ])


@app.route('/teacher/submissions', methods=['POST'])
def teacher_list_submissions():
    data = request.get_json() or {}
    teacher = get_user_from_payload(data)
    if not teacher:
        return jsonify({'error': 'User not found'}), 404
    if not check_role(teacher.role, ['teacher']):
        return jsonify({'error': 'Access denied'}), 403

    challenge_id = data.get('challenge_id')
    student_username = (data.get('student_username') or '').strip()

    q = Submission.query
    if challenge_id:
        q = q.filter(Submission.challenge_id == challenge_id)

    if student_username:
        student = User.query.filter_by(username=student_username).first()
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        q = q.filter(Submission.student_id == student.id)

    subs = q.order_by(Submission.id.desc()).limit(200).all()

    user_ids = list({s.student_id for s in subs})
    ch_ids = list({s.challenge_id for s in subs})
    users = {u.id: u.username for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    chs = {c.id: c.title for c in Challenge.query.filter(Challenge.id.in_(ch_ids)).all()} if ch_ids else {}

    return jsonify([
        {
            'id': s.id,
            'student_id': s.student_id,
            'student_username': users.get(s.student_id, ''),
            'challenge_id': s.challenge_id,
            'challenge_title': chs.get(s.challenge_id, ''),
            'result': s.result,
            'feedback_text': s.feedback_text,
            'code_json': s.code_json
        } for s in subs
    ])

@app.route('/submit', methods=['POST'])
def submit():
    data = request.get_json()
    username = data.get('username')
    challenge_id = data.get('challenge_id')
    code_json = data.get('code_json')

    user = User.query.filter_by(username=username).first()
    if not user:
        return jsonify({'error': 'User not found'}), 404

    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return jsonify({'error': 'Challenge not found'}), 404

    result, feedback = evaluate_code(
        code_json,
        challenge.required_blocks,
        user=user,
        challenge=challenge
    )

    submission = Submission(
        student_id=user.id,
        challenge_id=challenge.id,
        code_json=code_json,
        result=result,
        feedback_text=feedback
    )
    db.session.add(submission)
    db.session.commit()
    cache.clear()

    return jsonify({
        'message': 'Submission recorded successfully!',
        'student': user.username,
        'challenge': challenge.title,
        'result': result,
        'feedback': feedback
    })

@app.route('/admin', methods=['GET', 'POST'])
def admin_page():
    admin = db.session.get(User, session.get('user_id')) if session.get('user_id') else None

    if not admin or admin.role != 'admin':
        abort(403)

    if request.method == 'POST':
        if request.form.get('csrf_token') != session.get('csrf_token'):
            abort(403)

        action = request.form.get('action')

        if action == 'add':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            role = request.form.get('role')

            if not username or not password:
                flash('يرجى إدخال جميع البيانات')


            elif role not in ['student', 'teacher', 'parent']:
                flash('الدور غير مسموح')

            elif User.query.filter_by(username=username).first():
                flash('اسم المستخدم موجود مسبقاً')

            else:
                user = User(
                    username=username,
                    password=generate_password_hash(password),
                    role=role
                )

                db.session.add(user)
                db.session.commit()
                cache.clear()

                flash('تم إضافة المستخدم بنجاح')

        elif action == 'delete':
            user_id = request.form.get('user_id', type=int)
            user = db.session.get(User, user_id) if user_id else None

            if not user or user.role == 'admin':
                abort(403)

            Submission.query.filter_by(student_id=user.id).delete()
            ParentChild.query.filter_by(parent_id=user.id).delete()
            ParentChild.query.filter_by(child_id=user.id).delete()
            LinkCode.query.filter_by(child_id=user.id).delete()

            for challenge in user.challenges:
                challenge.created_by = None

            db.session.delete(user)
            db.session.commit()
            cache.clear()

            flash('تم حذف المستخدم بنجاح')

        return redirect('/admin')

    users = User.query.all()

    return render_template('admin.html', users=users)


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'تم تسجيل الخروج'})

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
