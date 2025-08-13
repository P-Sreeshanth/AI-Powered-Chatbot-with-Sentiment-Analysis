document.addEventListener('DOMContentLoaded', function() {
    const messageInput = document.getElementById('messageInput');
    const sendButton = document.getElementById('sendButton');
    const chatMessages = document.getElementById('chatMessages');
    const charCount = document.getElementById('charCount');
    const sentimentIndicator = document.getElementById('sentimentIndicator');
    const escalationNotice = document.getElementById('escalationNotice');

    // Character counter
    messageInput.addEventListener('input', function() {
        const count = this.value.length;
        charCount.textContent = count;
        
        if (count > 450) {
            charCount.style.color = '#e74c3c';
        } else if (count > 400) {
            charCount.style.color = '#f39c12';
        } else {
            charCount.style.color = '#95a5a6';
        }
    });

    // Send message on Enter key
    messageInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // Send button click
    sendButton.addEventListener('click', sendMessage);

    function sendMessage() {
        const message = messageInput.value.trim();
        
        if (!message) {
            return;
        }

        // Disable input while processing
        setInputState(false);
        
        // Add user message to chat
        addMessage(message, 'user');
        
        // Clear input
        messageInput.value = '';
        charCount.textContent = '0';
        charCount.style.color = '#95a5a6';
        
        // Show typing indicator
        showTypingIndicator();
        
        // Send to backend
        fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        })
        .then(response => response.json())
        .then(data => {
            // Remove typing indicator
            removeTypingIndicator();
            
            if (data.error) {
                addMessage('Sorry, I encountered an error. Please try again.', 'bot');
            } else {
                // Add bot response
                addMessage(data.bot_response, 'bot', data.timestamp);
                
                // Show sentiment indicator
                showSentimentIndicator(data.sentiment);
                
                // Show escalation notice if needed
                if (data.escalated) {
                    showEscalationNotice();
                }
            }
            
            // Re-enable input
            setInputState(true);
        })
        .catch(error => {
            console.error('Error:', error);
            removeTypingIndicator();
            addMessage('Sorry, I encountered a connection error. Please try again.', 'bot');
            setInputState(true);
        });
    }

    function addMessage(text, sender, timestamp = null) {
        const messageElement = document.createElement('div');
        messageElement.classList.add('message', `${sender}-message`);
        
        const avatar = document.createElement('div');
        avatar.classList.add('message-avatar');
        avatar.innerHTML = sender === 'user' ? '<i class="fas fa-user"></i>' : '<i class="fas fa-robot"></i>';
        
        const content = document.createElement('div');
        content.classList.add('message-content');
        
        // Handle HTML content for bot messages (convert markdown-style formatting)
        if (sender === 'bot') {
            // Convert simple markdown-style formatting to HTML
            text = text
                .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') // Bold text
                .replace(/• (.*?)(?=\n|$)/g, '<li>$1</li>') // List items
                .replace(/(\d+\. .*?)(?=\n|$)/g, '<li>$1</li>') // Numbered lists
                .replace(/\n/g, '<br>'); // Line breaks
            
            // Wrap consecutive list items in ul tags
            text = text.replace(/(<li>.*?<\/li>)(\s*<br>\s*<li>.*?<\/li>)*/g, function(match) {
                return '<ul>' + match.replace(/<br>\s*/g, '') + '</ul>';
            });
            
            content.innerHTML = text;
        } else {
            content.textContent = text;
        }
        
        if (timestamp) {
            const timeElement = document.createElement('div');
            timeElement.classList.add('message-timestamp');
            timeElement.textContent = formatTimestamp(timestamp);
            content.appendChild(timeElement);
        }
        
        messageElement.appendChild(avatar);
        messageElement.appendChild(content);
        
        chatMessages.appendChild(messageElement);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function showTypingIndicator() {
        const typingElement = document.createElement('div');
        typingElement.classList.add('message', 'bot-message');
        typingElement.id = 'typing-indicator';
        
        const avatar = document.createElement('div');
        avatar.classList.add('message-avatar');
        avatar.innerHTML = '<i class="fas fa-robot"></i>';
        
        const content = document.createElement('div');
        content.classList.add('message-content');
        
        const typingIndicator = document.createElement('div');
        typingIndicator.classList.add('typing-indicator');
        typingIndicator.innerHTML = `
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        `;
        
        content.appendChild(typingIndicator);
        typingElement.appendChild(avatar);
        typingElement.appendChild(content);
        
        chatMessages.appendChild(typingElement);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function removeTypingIndicator() {
        const typingElement = document.getElementById('typing-indicator');
        if (typingElement) {
            typingElement.remove();
        }
    }

    function showSentimentIndicator(sentiment) {
        const indicator = sentimentIndicator;
        const content = indicator.querySelector('.sentiment-content');
        const textSpan = content.querySelector('.sentiment-text');
        
        // Remove previous sentiment classes
        indicator.classList.remove('sentiment-positive', 'sentiment-neutral', 'sentiment-negative');
        
        // Add current sentiment class
        indicator.classList.add(`sentiment-${sentiment}`);
        
        // Set text
        const sentimentTexts = {
            positive: 'Positive sentiment detected',
            neutral: 'Neutral sentiment detected',
            negative: 'Negative sentiment detected'
        };
        
        textSpan.textContent = sentimentTexts[sentiment] || 'Sentiment analyzed';
        
        // Show indicator
        indicator.style.display = 'block';
        
        // Hide after 5 seconds
        setTimeout(() => {
            indicator.style.display = 'none';
        }, 5000);
    }

    function showEscalationNotice() {
        escalationNotice.style.display = 'block';
        
        // Hide after 10 seconds
        setTimeout(() => {
            escalationNotice.style.display = 'none';
        }, 10000);
    }

    function setInputState(enabled) {
        messageInput.disabled = !enabled;
        sendButton.disabled = !enabled;
        
        if (enabled) {
            messageInput.focus();
        }
    }

    function formatTimestamp(timestamp) {
        const date = new Date(timestamp);
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    // Auto-focus on input
    messageInput.focus();

    // Sample messages for demonstration
    const sampleMessages = [
        "How do I file a claim?",
        "What's covered in my auto policy?",
        "I'm very unhappy with the service",
        "Thank you for your help!",
        "What are my payment options?"
    ];

    // Add sample message buttons (optional)
    function addSampleMessageButtons() {
        const samplesContainer = document.createElement('div');
        samplesContainer.style.cssText = `
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            margin: 10px 0;
            padding: 0 20px;
        `;
        
        sampleMessages.forEach(message => {
            const button = document.createElement('button');
            button.textContent = message;
            button.style.cssText = `
                background: #ecf0f1;
                border: 1px solid #bdc3c7;
                border-radius: 20px;
                padding: 8px 16px;
                font-size: 0.9rem;
                cursor: pointer;
                transition: all 0.3s ease;
            `;
            
            button.addEventListener('click', () => {
                messageInput.value = message;
                messageInput.focus();
            });
            
            button.addEventListener('mouseenter', () => {
                button.style.background = '#3498db';
                button.style.color = 'white';
                button.style.borderColor = '#3498db';
            });
            
            button.addEventListener('mouseleave', () => {
                button.style.background = '#ecf0f1';
                button.style.color = '#2c3e50';
                button.style.borderColor = '#bdc3c7';
            });
            
            samplesContainer.appendChild(button);
        });
        
        // Insert before chat input
        const inputContainer = document.querySelector('.chat-input-container');
        inputContainer.parentNode.insertBefore(samplesContainer, inputContainer);
    }

    // Uncomment to add sample message buttons
    // addSampleMessageButtons();

    // Handle window resize
    window.addEventListener('resize', () => {
        // Scroll to bottom when window is resized
        setTimeout(() => {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }, 100);
    });

    // Add keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        // Alt + C to clear chat (for testing)
        if (e.altKey && e.key === 'c') {
            if (confirm('Clear chat history?')) {
                const messages = chatMessages.querySelectorAll('.message');
                messages.forEach((msg, index) => {
                    if (index > 0) { // Keep the first welcome message
                        msg.remove();
                    }
                });
            }
        }
        
        // Escape to clear current input
        if (e.key === 'Escape') {
            messageInput.value = '';
            charCount.textContent = '0';
            charCount.style.color = '#95a5a6';
        }
    });

    // Add connection status indicator
    function checkConnection() {
        fetch('/api/stats')
            .then(response => {
                if (response.ok) {
                    // Connection is good
                    document.body.classList.remove('offline');
                } else {
                    throw new Error('Connection issue');
                }
            })
            .catch(() => {
                // Connection issues
                document.body.classList.add('offline');
            });
    }

    // Check connection every 30 seconds
    setInterval(checkConnection, 30000);
    
    // Initial connection check
    checkConnection();
});
