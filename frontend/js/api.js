/**
 * Gharly API Utility
 * Handles all API requests with JWT authentication
 */

const localDemo = location.port === "5500" && ["localhost", "127.0.0.1"].includes(location.hostname);
const API_BASE_URL = localDemo ? "http://127.0.0.1:8000/api/v1" : "/api/v1";

function escapeHTML(value) {
    const span = document.createElement("span");
    span.textContent = value ?? "";
    return span.innerHTML;
}

async function apiRequest(endpoint, options = {}) {
    let token = localStorage.getItem("access_token");

    const headers = {
        "Content-Type": "application/json",
        ...options.headers
    };

    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    let response = await fetch(`${API_BASE_URL}${endpoint}`, { ...options, headers });

    // Token expired - try refresh
    if (response.status === 401 && localStorage.getItem("refresh_token")) {
        const refreshed = await refreshToken();
        if (refreshed) {
            headers["Authorization"] = `Bearer ${localStorage.getItem("access_token")}`;
            response = await fetch(`${API_BASE_URL}${endpoint}`, { ...options, headers });
        } else {
            // Refresh failed - clear auth and redirect
            handleAuthError();
            throw new Error("Session expired");
        }
    }

    // Still 401 after refresh attempt - session invalid
    if (response.status === 401) {
        handleAuthError();
        throw new Error("Session expired");
    }

    let data;
    try {
        data = await response.json();
    } catch (e) {
        data = {};
    }

    if (!response.ok) {
        throw new Error(data.error || data.detail || Object.values(data).flat().join(" ") || "Something went wrong");
    }
    return data;
}

async function refreshToken() {
    try {
        const res = await fetch(`${API_BASE_URL}/token/refresh/`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh: localStorage.getItem("refresh_token") })
        });
        if (res.ok) {
            const data = await res.json();
            localStorage.setItem("access_token", data.access);
            return true;
        }
    } catch (e) {}
    return false;
}

function handleAuthError() {
    // Clear all auth data
    ['access_token', 'refresh_token', 'gharly_user', 'gharly_profile_photo', 
     'login_phone', 'dev_otp'].forEach(key => localStorage.removeItem(key));
    
    // Redirect to login
    window.location.href = "/pages/login.html";
}
