from flask import Flask, render_template, request, jsonify
import imaplib
import email
from email.header import decode_header
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

IMAP_SERVER = os.getenv("IMAP_SERVER", "ssl0.ovh.net")
IMAP_PORT = int(os.getenv("IMAP_PORT", 993))

def decode_mime_words(text):
    """Décode les mots encodés en MIME (ex: =?utf-8?Q?...=)"""
    if not text:
        return ""
    decoded_parts = decode_header(text)
    decoded_string = ""
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            try:
                decoded_string += part.decode(encoding if encoding else 'utf-8', errors='ignore')
            except:
                decoded_string += part.decode('utf-8', errors='ignore')
        else:
            decoded_string += str(part)
    return decoded_string

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email_user = data.get('email')
    email_password = data.get('password')
    
    if not email_user or not email_password:
        return jsonify({'success': False, 'error': 'Email et mot de passe requis'})
    
    try:
        # Connexion IMAP
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        mail.login(email_user, email_password)
        mail.select('INBOX')
        
        # Recherche les emails (tous)
        status, messages = mail.search(None, 'ALL')
        if status != 'OK':
            return jsonify({'success': False, 'error': 'Impossible de lire les emails'})
        
        email_ids = messages[0].split()
        email_ids = email_ids[-50:]  # Derniers 50 emails (limite)
        
        emails_data = []
        
        for email_id in reversed(email_ids):
            status, msg_data = mail.fetch(email_id, '(RFC822)')
            if status != 'OK':
                continue
            
            msg = email.message_from_bytes(msg_data[0][1])
            
            # Sujet
            subject = decode_mime_words(msg.get('Subject', 'Sans sujet'))
            
            # Expéditeur
            from_ = decode_mime_words(msg.get('From', 'Inconnu'))
            
            # Date
            date = msg.get('Date', 'Date inconnue')
            
            # Corps du message
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    if content_type == 'text/plain':
                        try:
                            body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                            break
                        except:
                            pass
            else:
                try:
                    body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                except:
                    body = str(msg.get_payload())
            
            # Nettoyer le corps (prendre juste le début pour l'aperçu)
            body_preview = body[:500] + "..." if len(body) > 500 else body
            
            emails_data.append({
                'id': int(email_id),
                'subject': subject,
                'from': from_,
                'date': date,
                'body_preview': body_preview,
                'body_full': body
            })
        
        mail.close()
        mail.logout()
        
        return jsonify({'success': True, 'emails': emails_data})
    
    except imaplib.IMAP4.error as e:
        return jsonify({'success': False, 'error': f'Erreur de connexion : email ou mot de passe incorrect'})
    except Exception as e:
        return jsonify({'success': False, 'error': f'Erreur : {str(e)}'})

@app.route('/view_email', methods=['POST'])
def view_email():
    """Récupère un email complet par son ID"""
    data = request.get_json()
    email_user = data.get('email')
    email_password = data.get('password')
    email_id = data.get('email_id')
    
    if not email_user or not email_password or not email_id:
        return jsonify({'success': False, 'error': 'Informations manquantes'})
    
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        mail.login(email_user, email_password)
        mail.select('INBOX')
        
        status, msg_data = mail.fetch(str(email_id), '(RFC822)')
        if status != 'OK':
            return jsonify({'success': False, 'error': 'Impossible de lire l\'email'})
        
        msg = email.message_from_bytes(msg_data[0][1])
        
        # Sujet
        subject = decode_mime_words(msg.get('Subject', 'Sans sujet'))
        
        # Expéditeur
        from_ = decode_mime_words(msg.get('From', 'Inconnu'))
        
        # Date
        date = msg.get('Date', 'Date inconnue')
        
        # Corps
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == 'text/plain':
                    try:
                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                        break
                    except:
                        pass
        else:
            try:
                body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
            except:
                body = str(msg.get_payload())
        
        mail.close()
        mail.logout()
        
        return jsonify({
            'success': True,
            'subject': subject,
            'from': from_,
            'date': date,
            'body': body
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)