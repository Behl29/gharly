/**
 * Gharly Sidebar Component
 * Dynamic sidebar based on user role
 */

function loadSidebar() {
    const user = getCurrentUser();
    const role = user?.role || 'GUEST';
    
    let sidebarHTML = '';
    
    if (role === 'ADMIN') {
        sidebarHTML = `
            <a class="brand" href="#" onclick="goHome(); return false;" style="margin:0 8px 20px"><span class="brand-mark">G</span>Gharly</a>
            <div class="sidebar-section">
                <small class="sidebar-label">MAIN</small>
                <a href="/admin/dashboard.html">📊 Dashboard</a>
                <a href="/admin/bookings.html">📋 All Bookings</a>
                <a href="/admin/assign-partner.html">🔗 Assign Partner</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">USERS</small>
                <a href="/admin/customers.html">👥 Customers</a>
                <a href="/admin/partners.html">🔧 Partners</a>
                <a href="/admin/verification.html">✅ Verification</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">FINANCE</small>
                <a href="/admin/payments.html">💰 Payments</a>
                <a href="/admin/reports.html">📈 Reports</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">OTHER</small>
                <a href="/admin/reviews.html">⭐ Reviews</a>
                <a href="/admin/settings.html">⚙️ Settings</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">ACCOUNT</small>
                <a href="/pages/profile.html">👤 My Profile</a>
                <a href="#" onclick="logout(); return false;">🚪 Logout</a>
            </div>
        `;
    } else if (role === 'PARTNER') {
        sidebarHTML = `
            <a class="brand" href="#" onclick="goHome(); return false;" style="margin:0 8px 20px"><span class="brand-mark">G</span>Gharly</a>
            <div class="sidebar-section">
                <small class="sidebar-label">MAIN</small>
                <a href="/partner/dashboard.html">📊 Dashboard</a>
                <a href="/partner/jobs.html">📋 My Jobs</a>
                <a href="/partner/new-job.html">🆕 New Requests</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">SCHEDULE</small>
                <a href="/partner/availability.html">📅 Availability</a>
                <a href="/partner/in-progress.html">🔄 In Progress</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">EARNINGS</small>
                <a href="/partner/earnings.html">💰 Earnings</a>
                <a href="/partner/ratings.html">⭐ Ratings</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">ACCOUNT</small>
                <a href="/partner/profile.html">🔧 Partner Profile</a>
                <a href="/pages/profile.html">👤 My Account</a>
                <a href="#" onclick="logout(); return false;">🚪 Logout</a>
            </div>
        `;
    } else if (role === 'CUSTOMER') {
        sidebarHTML = `
            <a class="brand" href="#" onclick="goHome(); return false;" style="margin:0 8px 20px"><span class="brand-mark">G</span>Gharly</a>
            <div class="sidebar-section">
                <small class="sidebar-label">MAIN</small>
                <a href="/pages/my-bookings.html">📋 My Bookings</a>
                <a href="/pages/services.html">🏠 Book Service</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">NOTIFICATIONS</small>
                <a href="/pages/notifications.html">🔔 Notifications</a>
            </div>
            <div class="sidebar-section">
                <small class="sidebar-label">ACCOUNT</small>
                <a href="/pages/profile.html">👤 My Profile</a>
                <a href="#" onclick="logout(); return false;">🚪 Logout</a>
            </div>
        `;
    } else {
        // Guest
        sidebarHTML = `
            <a class="brand" href="/index.html" style="margin:0 8px 20px"><span class="brand-mark">G</span>Gharly</a>
            <div class="sidebar-section">
                <a href="/pages/services.html">🏠 Services</a>
                <a href="/pages/login.html">🔑 Login</a>
                <a href="/pages/register.html">📝 Register</a>
                <a href="/pages/partner-register.html">🤝 Become Partner</a>
            </div>
        `;
    }
    
    const sidebar = document.getElementById('sidebar');
    if (sidebar) {
        sidebar.innerHTML = sidebarHTML;
        highlightCurrentPage();
    }
}

function highlightCurrentPage() {
    const currentPath = window.location.pathname;
    const links = document.querySelectorAll('#sidebar a');
    links.forEach(link => {
        const href = link.getAttribute('href');
        if (href && href === currentPath) {
            link.classList.add('active');
        }
        // Partial match for booking flow
        if (currentPath.includes('service') || currentPath.includes('location') || 
            currentPath.includes('date-time') || currentPath.includes('confirmation')) {
            if (href && href.includes('services.html')) {
                link.classList.add('active');
            }
        }
    });
}

// Auto load sidebar when DOM ready
document.addEventListener('DOMContentLoaded', loadSidebar);
