import { authAPI } from './api';

export interface User {
  username: string;
  email: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
}

class AuthService {
  private tokenKey = 'token';
  private userKey = 'user';
  private cookieName = 'access_token';
  
  private setCookie(name: string, value: string, days: number = 30): void {
    if (typeof window === 'undefined') return;
    const expires = new Date();
    expires.setTime(expires.getTime() + days * 24 * 60 * 60 * 1000);
    const isLocalhost = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
    const sameSite = isLocalhost ? 'Lax' : 'None';
    const secure = !isLocalhost ? ';Secure' : '';
    document.cookie = `${name}=${value};expires=${expires.toUTCString()};path=/;SameSite=${sameSite}${secure}`;
  }
  
  private getCookie(name: string): string | null {
    if (typeof window === 'undefined') return null;
    const nameEQ = name + '=';
    const ca = document.cookie.split(';');
    for (let i = 0; i < ca.length; i++) {
      let c = ca[i];
      while (c.charAt(0) === ' ') c = c.substring(1, c.length);
      if (c.indexOf(nameEQ) === 0) return c.substring(nameEQ.length, c.length);
    }
    return null;
  }
  
  private deleteCookie(name: string): void {
    if (typeof window === 'undefined') return;
    document.cookie = `${name}=;expires=Thu, 01 Jan 1970 00:00:00 UTC;path=/;`;
  }

  async login(username: string, password: string): Promise<{ token: string; user: User }> {
    try {
      const response = await authAPI.login(username, password);
      const { access_token } = response.data;
      
      // Save token in cookie - will be sent via Authorization header in all API requests
      this.setCookie(this.cookieName, access_token, 30);
      
      // Verify cookie was saved
      const savedToken = this.getCookie(this.cookieName);
      if (savedToken) {
        console.log('[Auth Service] Token saved successfully in cookie:', savedToken.substring(0, 30) + '...');
      } else {
        console.error('[Auth Service] Failed to save token in cookie!');
      }
      
      return { token: access_token, user: { username, email: '' } };
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || 'Login failed');
    }
  }

  async signup(username: string, email: string, password: string): Promise<User> {
    try {
      const response = await authAPI.signup(username, email, password);
      const { username: userUsername, email: userEmail } = response.data;
      
      return { username: userUsername, email: userEmail };
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || 'Signup failed');
    }
  }

  async logout(): Promise<void> {
    try {
      await authAPI.logout();
    } catch (error) {
      console.warn('Logout request failed:', error);
    } finally {
      this.deleteCookie(this.cookieName);
    }
  }

  getToken(): string | null {
    // Only use cookies, no localStorage
    return this.getCookie(this.cookieName);
  }

  getUser(): User | null {
    // User info should come from API, not localStorage
    // For now, return null - can be fetched from API if needed
    return null;
  }

  isAuthenticated(): boolean {
    return this.getToken() !== null;
  }
}

export const authService = new AuthService();
