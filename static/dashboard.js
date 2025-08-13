document.addEventListener('DOMContentLoaded', function() {
    // Chart variables
    let sentimentChart = null;
    let volumeChart = null;
    
    // DOM elements
    const refreshBtn = document.getElementById('refreshBtn');
    const resetBtn = document.getElementById('resetBtn');
    const totalChats = document.getElementById('totalChats');
    const positiveChats = document.getElementById('positiveChats');
    const neutralChats = document.getElementById('neutralChats');
    const negativeChats = document.getElementById('negativeChats');
    const escalatedList = document.getElementById('escalatedList');
    const escalatedCount = document.getElementById('escalatedCount');
    const escalationRate = document.getElementById('escalationRate');
    const satisfactionRate = document.getElementById('satisfactionRate');

    // Event listeners
    refreshBtn.addEventListener('click', loadDashboardData);
    resetBtn.addEventListener('click', resetStatistics);

    // Load initial data
    loadDashboardData();

    // Auto-refresh every 30 seconds
    setInterval(loadDashboardData, 30000);

    function loadDashboardData() {
        showLoadingState();
        
        fetch('/api/stats')
            .then(response => response.json())
            .then(data => {
                updateStatCards(data);
                updateCharts(data);
                updateEscalatedList(data.escalated_chats);
                updateMetrics(data);
                hideLoadingState();
            })
            .catch(error => {
                console.error('Error loading dashboard data:', error);
                showErrorState();
            });
    }

    function updateStatCards(data) {
        totalChats.textContent = data.total_chats || 0;
        positiveChats.textContent = data.positive_chats || 0;
        neutralChats.textContent = data.neutral_chats || 0;
        negativeChats.textContent = data.negative_chats || 0;

        // Animate counters
        animateCounter(totalChats);
        animateCounter(positiveChats);
        animateCounter(neutralChats);
        animateCounter(negativeChats);
    }

    function updateCharts(data) {
        updateSentimentChart(data);
        updateVolumeChart(data);
    }

    function updateSentimentChart(data) {
        const ctx = document.getElementById('sentimentChart').getContext('2d');
        
        if (sentimentChart) {
            sentimentChart.destroy();
        }

        const chartData = {
            labels: ['Positive', 'Neutral', 'Negative'],
            datasets: [{
                data: [
                    data.positive_chats || 0,
                    data.neutral_chats || 0,
                    data.negative_chats || 0
                ],
                backgroundColor: [
                    '#27ae60',
                    '#f39c12',
                    '#e74c3c'
                ],
                borderWidth: 0,
                hoverOffset: 4
            }]
        };

        sentimentChart = new Chart(ctx, {
            type: 'doughnut',
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true,
                            font: {
                                size: 12,
                                family: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif"
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = total > 0 ? Math.round((context.parsed / total) * 100) : 0;
                                return `${context.label}: ${context.parsed} (${percentage}%)`;
                            }
                        }
                    }
                },
                animation: {
                    animateRotate: true,
                    duration: 1000
                }
            }
        });
    }

    function updateVolumeChart(data) {
        const ctx = document.getElementById('volumeChart').getContext('2d');
        
        if (volumeChart) {
            volumeChart.destroy();
        }

        // Generate sample time series data (in a real app, this would come from the backend)
        const now = new Date();
        const labels = [];
        const chatData = [];
        
        // Generate last 7 days of data
        for (let i = 6; i >= 0; i--) {
            const date = new Date(now);
            date.setDate(date.getDate() - i);
            labels.push(date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }));
            
            // Simulate data based on current totals
            const dailyChats = Math.floor((data.total_chats || 0) / 7) + Math.floor(Math.random() * 10);
            chatData.push(dailyChats);
        }

        const chartData = {
            labels: labels,
            datasets: [{
                label: 'Daily Conversations',
                data: chatData,
                borderColor: '#3498db',
                backgroundColor: 'rgba(52, 152, 219, 0.1)',
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#3498db',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 6,
                pointHoverRadius: 8
            }]
        };

        volumeChart = new Chart(ctx, {
            type: 'line',
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#ffffff',
                        bodyColor: '#ffffff',
                        borderColor: '#3498db',
                        borderWidth: 1
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            font: {
                                size: 11,
                                family: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif"
                            }
                        }
                    },
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        ticks: {
                            font: {
                                size: 11,
                                family: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif"
                            }
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeInOutQuart'
                }
            }
        });
    }

    function updateEscalatedList(escalatedChats) {
        escalatedCount.textContent = `${escalatedChats.length} items`;
        
        if (escalatedChats.length === 0) {
            escalatedList.innerHTML = `
                <div class="no-escalated">
                    <i class="fas fa-check-circle"></i>
                    <p>No escalated chats at the moment. Great job!</p>
                </div>
            `;
            return;
        }

        escalatedList.innerHTML = '';
        
        // Sort by timestamp (newest first)
        const sortedChats = escalatedChats
            .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
            .slice(0, 20); // Show only last 20

        sortedChats.forEach(chat => {
            const escalatedItem = document.createElement('div');
            escalatedItem.classList.add('escalated-item');
            
            const timestamp = new Date(chat.timestamp).toLocaleString();
            const sentimentScore = (chat.sentiment_score || 0).toFixed(3);
            
            escalatedItem.innerHTML = `
                <div class="escalated-header">
                    <span class="escalated-time">${timestamp}</span>
                    <span class="escalated-score">Score: ${sentimentScore}</span>
                </div>
                <div class="escalated-message">
                    <strong>Customer:</strong> ${escapeHtml(chat.user_message)}
                </div>
                <div class="escalated-response">
                    <strong>Bot Response:</strong> ${escapeHtml(chat.bot_response)}
                </div>
            `;
            
            escalatedList.appendChild(escalatedItem);
        });
    }

    function updateMetrics(data) {
        const total = data.total_chats || 0;
        const negative = data.negative_chats || 0;
        const positive = data.positive_chats || 0;
        
        // Calculate escalation rate
        const escalationRateValue = total > 0 ? Math.round((negative / total) * 100) : 0;
        escalationRate.textContent = `${escalationRateValue}%`;
        
        // Calculate satisfaction rate (positive / total)
        const satisfactionRateValue = total > 0 ? Math.round((positive / total) * 100) : 0;
        satisfactionRate.textContent = `${satisfactionRateValue}%`;
    }

    function resetStatistics() {
        if (!confirm('Are you sure you want to reset all statistics? This action cannot be undone.')) {
            return;
        }

        fetch('/api/reset-stats', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.message) {
                alert('Statistics reset successfully!');
                loadDashboardData();
            }
        })
        .catch(error => {
            console.error('Error resetting statistics:', error);
            alert('Error resetting statistics. Please try again.');
        });
    }

    function animateCounter(element) {
        const target = parseInt(element.textContent);
        const duration = 1000;
        const step = target / (duration / 16);
        let current = 0;

        const timer = setInterval(() => {
            current += step;
            if (current >= target) {
                current = target;
                clearInterval(timer);
            }
            element.textContent = Math.floor(current);
        }, 16);
    }

    function showLoadingState() {
        refreshBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
        refreshBtn.disabled = true;
    }

    function hideLoadingState() {
        refreshBtn.innerHTML = '<i class="fas fa-sync-alt"></i> Refresh';
        refreshBtn.disabled = false;
    }

    function showErrorState() {
        refreshBtn.innerHTML = '<i class="fas fa-exclamation-triangle"></i> Error';
        refreshBtn.disabled = false;
        
        setTimeout(() => {
            refreshBtn.innerHTML = '<i class="fas fa-sync-alt"></i> Refresh';
        }, 3000);
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // Add keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        // R key to refresh
        if (e.key === 'r' || e.key === 'R') {
            if (!e.ctrlKey && !e.metaKey) {
                e.preventDefault();
                loadDashboardData();
            }
        }
        
        // Alt + R to reset
        if (e.altKey && (e.key === 'r' || e.key === 'R')) {
            e.preventDefault();
            resetStatistics();
        }
    });

    // Handle window visibility change
    document.addEventListener('visibilitychange', () => {
        if (!document.hidden) {
            // Page became visible, refresh data
            loadDashboardData();
        }
    });

    // Export functionality (optional)
    window.exportData = function() {
        fetch('/api/stats')
            .then(response => response.json())
            .then(data => {
                const dataStr = JSON.stringify(data, null, 2);
                const dataBlob = new Blob([dataStr], { type: 'application/json' });
                const url = URL.createObjectURL(dataBlob);
                const link = document.createElement('a');
                link.href = url;
                link.download = `chatbot-stats-${new Date().toISOString().split('T')[0]}.json`;
                link.click();
                URL.revokeObjectURL(url);
            });
    };
});
