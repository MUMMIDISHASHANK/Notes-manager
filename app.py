from flask import Flask,render_template,redirect,url_for,request,session,send_file,flash
import smtplib
from email.message import EmailMessage
import random
import re
import os
import io
import pandas as pd
import reportlab 
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from docx import Document
from io import BytesIO
from database import (db_init, db_verification_insert, 
                      db_verifyotp, db_insert, db_login,
                      db_checkuser,db_updatepassword,db_getnotes,
                      db_notesinsert, db_getnote,db_updatenote,
                      db_deletenote, db_insertfile,db_getfiles,
                      db_getfile, db_deletefile, db_search)
from itsdangerous import URLSafeTimedSerializer
app=Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
db_init()
app.secret_key='my app'
serializer=URLSafeTimedSerializer(secret_key=app.secret_key)
admin_email='mummidishashank5465@gmail.com'
admin_password='xrnj nbht koss mbjp'
def send_mail(to_email,body):
    msg=EmailMessage()
    msg.set_content(body)
    msg['To']=to_email
    msg['From']=admin_email
    msg['Subject']='OTP Verification'

    with smtplib.SMTP_SSL('smtp.gmail.com',465) as smtp:
        smtp.login(admin_email,admin_password)
        smtp.send_message(msg)
    


@app.route('/')
def home():    
    return render_template('home.html')

@app.route('/register', methods = ['POST', 'GET'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if not re.match(r'^[\w\.-]+@[\w]+\.[\w]+$', email):
            message = 'Invalid Email'
            message_type = 'error'
            return render_template('register.html', message = message, message_type = message_type)
        
        elif not ((5 <= len(password) <= 8) and (password[0].isupper()) and (not password.isalnum())):
            message = '''Password should have a min of 5 and max of 8 characters.
            First character should be upper case. There should be atleast one 
            character other than alphabets and numbers.            
                      '''
            message_type = 'error'
            return render_template('register.html', message = message, message_type = message_type)
        
        elif db_checkuser(email):
            message = "Email already exists"
            message_type = 'error'
            return render_template('login.html', message = message, message_type = message_type)
        
        otp = str(random.randint(100000, 999999))
        body = f'Your OTP for verification is {otp}'
        send_mail(email, body)
        db_verification_insert(username, email, password, otp)
        return redirect(url_for('verify_otp', email = email))
    return render_template('register.html')

@app.route('/verify_otp/<email>',methods = ['POST', 'GET'])
def verify_otp(email):
    message = ''
    msg_type = ''
    
    if request.method == 'POST':
        otp = request.form.get('otp')
        status = db_verifyotp(email,otp)
        if status:
            db_insert(email)
            return redirect(url_for('login'))
        else:
            message = 'Invalid OTP'
            msg_type = 'error' 
               
    return render_template('verify_otp.html',email = email, message = message, message_type = msg_type)

@app.route('/login', methods = ['POST', 'GET'])
def login():
    message = ''
    message_type = ''
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = db_login(username, password)
        user_id = user['USER_ID']
        if user:
            session['user_id'] = user_id
            session['username'] = username
            return redirect(url_for('dashboard'))
            
        else:
            message = 'Bad credentials'
            message_type = 'error'        
    return render_template('login.html', message = message, message_type = message_type)

@app.route('/dashboard')
def dashboard():
    if 'user_id'in session:
        return render_template('dashboard.html')    
    return redirect(url_for('login'))


@app.route('/forgot_password', methods = ['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        if db_checkuser(email):
            token = serializer.dumps(email, salt = 'password-reset')
            reset_url = url_for('reset_password', token = token, _external = True )
            body = f"Please click on this link to reset: {reset_url}" 
            send_mail(email,body) 
            msg = "Email sent" 
            msg_type = 'success'
            return render_template('login.html', message = msg, message_type= msg_type)   
        else:
            msg = 'Not a registered User'
            msg_type = 'error'
            return render_template('register.html', message = msg, message_type = msg_type)
    return render_template('forgot_password.html')

@app.route('/reset_password/<token>', methods = ['GET', 'POST'])
def reset_password(token):
    email = serializer.loads(token, salt = 'password-reset')
    if request.method == 'POST':
        new_password = request.form.get('password')
        db_updatepassword(email, new_password)
        msg = 'Updated Successfully'
        msg_type = 'success'
        return render_template('login.html', message = msg, message_type = msg_type)
        
    return render_template('reset_password.html', token = token)
   
@app.route('/add_note', methods = ['GET', 'POST'])
def add_note():
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        user_id = session.get('user_id')
        db_notesinsert(user_id, title, content)
        return redirect(url_for('view_notes'))
    return render_template('add_note.html')

@app.route('/view_notes')
def view_notes():
    user_id = session['user_id']
    notes = db_getnotes(user_id)
    print(notes)
    return render_template('view_notes.html', notes = notes)

@app.route('/view_note/<nid>')
def view_note(nid): 
    note = db_getnote(nid)  
    return render_template('view_note.html', note = note)

@app.route('/update_note/<nid>', methods = ['POST', 'GET'])
def update_note(nid):
    note = db_getnote(nid)
    if request.method == 'POST':
        title = request.form.get('title') 
        content = request.form.get('content')  
        user_id = session['user_id']
        db_updatenote(user_id, nid, content)
        msg = 'Updated successfully'
        msg_type = 'success'
        return redirect(url_for('view_notes'))
        
    return render_template('update_note.html', note = note)

@app.route('/delete_note/<nid>')
def delete_note(nid):  
    db_deletenote(nid)      
    return redirect(url_for('view_notes'))

@app.route('/upload_file', methods = ['POST', 'GET'])
def upload_file():
    if request.method == 'POST':
        file = request.files.get('file')
        file_name = file.filename
        file_path = os.path.join(app.config['UPLOAD_FOLDER'],file_name)
        file.save(file_path)
        user_id = session['user_id']
        db_insertfile(user_id,file_name, file_path)
        return redirect(url_for('view_files'))
    return render_template('upload_file.html')

@app.route('/view_files')
def view_files():
    user_id = session['user_id']
    files = db_getfiles(user_id)
    return render_template('view_files.html', files = files)

@app.route('/view_file/<fid>')
def view_file(fid):
    file = db_getfile(fid)
    file_path = file['FILE_PATH']
    return send_file(file_path, as_attachment = False)

@app.route('/dowload_file/<fid>')
def download_file(fid):
    file = db_getfile(fid)
    file_path = file['FILE_PATH']
    return send_file(file_path, as_attachment = True)

@app.route('/delete_file/<fid>')
def delete_file(fid):
    file = db_getfile(fid)
    file_path = file['FILE_PATH']
    os.remove(file_path)
    db_deletefile(fid)
    return redirect(url_for('view_files'))
    
@app.route('/search', methods = ['POST', 'GET'])
def search():
    if not session['user_id']:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        query = request.form.get('query')
        user_id = session['user_id']
        notes = db_search(query,user_id)
        return render_template('search.html', notes = notes)
    return render_template('search.html')

@app.route('/export_notes', methods=['POST', 'GET'])
def export_notes():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    notes = db_getnotes(user_id)  # fetch all notes

    if request.method == 'GET':
        return render_template('export_notes.html', notes=notes)

    # POST -> handle export
    exclude_ids = request.form.getlist("exclude_notes")  # list of NOTES_ID strings
    fmt = request.form.get("format")

    # filter out excluded notes
    filtered_notes = [n for n in notes if str(n['NOTES_ID']) not in exclude_ids]

    if not filtered_notes:
        message = "No notes selected for export"
        return render_template('export_notes.html', notes=notes,
                               message=message, message_type="error")

    # continue with export logic...
    df = pd.DataFrame(filtered_notes)
    buffer = BytesIO()

    if fmt == "csv":
        df.to_csv(buffer, index=False)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="notes.csv",
                         mimetype="text/csv")

    elif fmt == "xlsx":
        df.to_excel(buffer, index=False)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="notes.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    elif fmt == "pdf":
        doc = SimpleDocTemplate(buffer)
        styles = getSampleStyleSheet()
        content = []
        for note in filtered_notes:
            content.append(Paragraph(f"<b>{note['TITLE']}</b>", styles['Heading2']))
            content.append(Paragraph(note['CONTENT'], styles['Normal']))
        doc.build(content)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="notes.pdf",
                         mimetype="application/pdf")

    elif fmt == "docx":
        document = Document()
        for note in filtered_notes:
            document.add_heading(note['TITLE'], level=2)
            document.add_paragraph(note['CONTENT'])
        document.save(buffer)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="notes.docx",
                         mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

    else:
        return render_template('export_notes.html', notes=notes,
                               message="Invalid Export Format", message_type="error")


@app.route('/logout')
def logout():
    if 'user_id' in session:
        session.clear()        
    return render_template('login.html')
app.run(debug=True,port=5014)
