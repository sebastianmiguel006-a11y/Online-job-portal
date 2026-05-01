from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from models.message_model import Message
from models.user_model import User
from routes.email_service import send_message_notification_email
from datetime import datetime

messaging = Blueprint("messaging", __name__)

@messaging.route("/messages")
def view_messages():
    """View user's messages"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    
    # Fetch all messages for user
    all_messages = Message.get_all()
    
    # Filter messages where user is sender or receiver
    user_messages = [m for m in all_messages if m['sender_id'] == user_id or m['receiver_id'] == user_id]
    
    # Group messages by conversation
    conversations = {}
    for msg in user_messages:
        other_user_id = msg['receiver_id'] if msg['sender_id'] == user_id else msg['sender_id']
        
        if other_user_id not in conversations:
            conversations[other_user_id] = {
                'user': User.get_by_id(other_user_id),
                'messages': []
            }
        conversations[other_user_id]['messages'].append(msg)
    
    # Sort messages by date
    for conv in conversations.values():
        conv['messages'].sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    
    return render_template("messaging/messages.html", conversations=conversations)

@messaging.route("/messages/<int:user_id>")
def view_conversation(user_id):
    """View conversation with a specific user"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    current_user_id = session['user_id']
    other_user = User.get_by_id(user_id)
    
    if not other_user:
        flash("User not found")
        return redirect(url_for('messaging.view_messages'))
    
    # Fetch all messages
    all_messages = Message.get_all()
    
    # Filter messages for this conversation
    conversation = [m for m in all_messages if 
                   (m['sender_id'] == current_user_id and m['receiver_id'] == user_id) or
                   (m['sender_id'] == user_id and m['receiver_id'] == current_user_id)]
    
    # Sort by timestamp
    conversation.sort(key=lambda x: x.get('timestamp', ''))
    
    return render_template("messaging/conversation.html", other_user=other_user, messages=conversation)

@messaging.route("/messages/send", methods=['POST'])
def send_message():
    """Send a message to another user"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    receiver_id = request.form.get('receiver_id')
    content = request.form.get('content', '').strip()
    
    if not receiver_id or not content:
        flash("Please fill out all fields")
        return redirect(url_for('messaging.view_messages'))
    
    sender_id = session['user_id']
    
    # Validate receiver exists
    receiver = User.get_by_id(int(receiver_id))
    if not receiver:
        flash("User not found")
        return redirect(url_for('messaging.view_messages'))
    
    # Create message
    Message.create(sender_id, int(receiver_id), content)
    
    # Send email notification to receiver
    sender = User.get_by_id(sender_id)
    send_message_notification_email(
        receiver['name'],
        receiver['email'],
        sender['name'],
        content
    )
    
    flash("Message sent successfully!")
    return redirect(url_for('messaging.view_conversation', user_id=receiver_id))

@messaging.route("/api/send-quick-message", methods=['POST'])
def send_quick_message():
    """API endpoint to send quick message (for AJAX)"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    data = request.get_json()
    receiver_id = data.get('receiver_id')
    content = data.get('content', '').strip()
    
    if not receiver_id or not content:
        return jsonify({'success': False, 'error': 'Missing fields'}), 400
    
    sender_id = session['user_id']
    
    # Validate receiver exists
    receiver = User.get_by_id(int(receiver_id))
    if not receiver:
        return jsonify({'success': False, 'error': 'User not found'}), 404
    
    # Create message
    Message.create(sender_id, int(receiver_id), content)
    
    # Send email notification to receiver
    sender = User.get_by_id(sender_id)
    send_message_notification_email(
        receiver['name'],
        receiver['email'],
        sender['name'],
        content
    )
    
    return jsonify({'success': True, 'message': 'Message sent successfully'})
