/**
 * Gharly Authentication System
 * Production-style auth guard with reliable back button handling
 */

// ============ Core Auth Functions ============

function isLoggedIn() {
    return !!localStorage.getItem('access_token') && !!localStorage.getItem('gharly_user');
}

function getCurrentUser() {
    try {
        return JSON.parse(localStorage.getItem('gharly_user'));
    } catch (e) {
        return null;
    }
}

function getUser() {
    return getCurrentUser();
}

function getAccessToken() {
    return localStorage.getItem('access_token');
}

function getUserRole() {
    return getCurrentUser()?.role || null;
}

// ============ Logout ============

function logout() {
    // Clear all auth data
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('gharly_user');
    localStorage.removeItem('gharly_profile_photo');
    localStorage.removeItem('login_phone');
    localStorage.removeItem('dev_otp');
    
    // Clear booking data
    ['gharly_service', 'gharly_service_id', 'gharly_duration', 'gharly_duration_id',
     'gharly_price', 'gharly_address_id', 'gharly_booking_date', 'gharly_start_time',
     'gharly_last_booking'].forEach(k => localStorage.removeItem(k));
    
    // Go to login
    window.location.href = '/pages/login.html';
}

// ============ Redirects ============

function getHomeForRole(role) {
    if (role === 'ADMIN') return '/admin/dashboard.html';
    if (role === 'PARTNER') return '/partner/dashboard.html';
    return '/pages/my-bookings.html';
}

function redirectAfterLogin() {
    const user = getCurrentUser();
    if (user) {
        window.location.href = getHomeForRole(user.role);
    } else {
        window.location.href = '/index.html';
    }
}

function goHome() {
    if (isLoggedIn()) {
        window.location.href = getHomeForRole(getUserRole());
    } else {
        window.location.href = '/index.html';
    }
}

// ============ Auth Guards ============

function requireAuth(loginUrl = '/pages/login.html') {
    if (!isLoggedIn()) {
        window.location.href = loginUrl;
        return false;
    }
    return true;
}

function requireLogin() {
    return requireAuth();
}

function requireCustomer() {
    if (!isLoggedIn()) {
        window.location.href = '/pages/login.html';
        return false;
    }
    
    const role = getUserRole();
    if (role === 'PARTNER') {
        window.location.href = '/partner/dashboard.html';
        return false;
    }
    if (role === 'ADMIN') {
        window.location.href = '/admin/dashboard.html';
        return false;
    }
    return true;
}

function requirePartner() {
    if (!isLoggedIn()) {
        window.location.href = '/pages/partner-login.html';
        return false;
    }
    
    const role = getUserRole();
    if (role === 'CUSTOMER') {
        window.location.href = '/pages/my-bookings.html';
        return false;
    }
    if (role === 'ADMIN') {
        window.location.href = '/admin/dashboard.html';
        return false;
    }
    return true;
}

function requireAdmin() {
    if (!isLoggedIn()) {
        window.location.href = '/pages/login.html';
        return false;
    }
    
    const role = getUserRole();
    if (role === 'CUSTOMER') {
        window.location.href = '/pages/my-bookings.html';
        return false;
    }
    if (role === 'PARTNER') {
        window.location.href = '/partner/dashboard.html';
        return false;
    }
    return true;
}

function redirectIfLoggedIn() {
    if (isLoggedIn()) {
        redirectAfterLogin();
        return true;
    }
    return false;
}

// ============ Page Protection with Back Button Handling ============

function protectCustomerPage() {
    if (!requireCustomer()) return false;
    _setupBackButtonProtection(requireCustomer);
    return true;
}

function protectPartnerPage() {
    if (!requirePartner()) return false;
    _setupBackButtonProtection(requirePartner);
    return true;
}

function protectAdminPage() {
    if (!requireAdmin()) return false;
    _setupBackButtonProtection(requireAdmin);
    return true;
}

function setupAuthGuard(guardFn) {
    if (!guardFn()) return false;
    _setupBackButtonProtection(guardFn);
    return true;
}

// ============ Back Button Protection ============

function _setupBackButtonProtection(guardFn) {
    // Method 1: pageshow event (fires on back/forward navigation in some browsers)
    window.addEventListener('pageshow', function(event) {
        if (event.persisted) {
            if (!guardFn()) return;
        }
    });
    
    // Method 2: visibilitychange (fires when tab becomes visible)
    document.addEventListener('visibilitychange', function() {
        if (document.visibilityState === 'visible') {
            guardFn();
        }
    });
    
    // Method 3: focus event (fires when window gets focus)
    window.addEventListener('focus', function() {
        guardFn();
    });
    
    // Method 4: Polling - check every 500ms if still logged in
    // This catches the back button case reliably
    setInterval(function() {
        if (!isLoggedIn()) {
            guardFn();
        }
    }, 500);
}

// ============ Login Page Protection ============

function setupLoginPageProtection() {
    // If already logged in, redirect to dashboard
    if (redirectIfLoggedIn()) return;
    
    // Listen for login in another tab
    window.addEventListener('storage', function(event) {
        if (event.key === 'access_token' && event.newValue) {
            redirectAfterLogin();
        }
    });
}
