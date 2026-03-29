import { Injectable, Inject, PLATFORM_ID } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, BehaviorSubject } from 'rxjs';
import { tap } from 'rxjs/operators';
import { isPlatformBrowser } from '@angular/common';
import { environment } from '../../environments/environment';

interface LoginResponse {
    access_token: string;
    token_type: string;
    role: string;
}

interface TokenData {
    username: string;
    role: string;
}

@Injectable({
    providedIn: 'root'
})
export class AuthService {
    private apiUrl = environment.apiUrl;
    private currentRoleSubject = new BehaviorSubject<string>('');
    public currentRole$ = this.currentRoleSubject.asObservable();

    constructor(
        private http: HttpClient,
        private router: Router,
        @Inject(PLATFORM_ID) private platformId: Object
    ) {
        // Initialize role from localStorage
        if (isPlatformBrowser(this.platformId)) {
            const role = localStorage.getItem('userRole') || '';
            this.currentRoleSubject.next(role);
        }
    }

    /**
     * Login as user (anonymous, no credentials required)
     */
    loginAsUser(): void {
        if (isPlatformBrowser(this.platformId)) {
            localStorage.setItem('userRole', 'user');
            this.currentRoleSubject.next('user');
            this.router.navigate(['/main']);
        }
    }

    /**
     * Login as admin with credentials
     */
    loginAsAdmin(username: string, password: string): Observable<LoginResponse> {
        return this.http.post<LoginResponse>(`${this.apiUrl}/api/auth/login`, {
            username,
            password
        }).pipe(
            tap(response => {
                if (isPlatformBrowser(this.platformId)) {
                    localStorage.setItem('authToken', response.access_token);
                    localStorage.setItem('userRole', response.role);
                    this.currentRoleSubject.next(response.role);
                }
            })
        );
    }

    /**
     * Verify JWT token
     */
    verifyToken(): Observable<TokenData> {
        const token = this.getToken();
        return this.http.post<TokenData>(`${this.apiUrl}/api/auth/verify`, {}, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
    }

    /**
     * Logout
     */
    logout(): void {
        if (isPlatformBrowser(this.platformId)) {
            localStorage.removeItem('authToken');
            localStorage.removeItem('userRole');
            sessionStorage.removeItem('calibrated'); // Clear calibration
            this.currentRoleSubject.next('');
            this.router.navigate(['/login']);
        }
    }

    /**
     * Get stored JWT token
     */
    getToken(): string | null {
        if (isPlatformBrowser(this.platformId)) {
            return localStorage.getItem('authToken');
        }
        return null;
    }

    /**
     * Get current user role
     */
    getRole(): string {
        if (isPlatformBrowser(this.platformId)) {
            return localStorage.getItem('userRole') || '';
        }
        return '';
    }

    /**
     * Check if user is authenticated (either user or admin)
     */
    isAuthenticated(): boolean {
        return this.getRole() !== '';
    }

    /**
     * Check if current user is admin
     */
    isAdmin(): boolean {
        return this.getRole() === 'admin';
    }

    /**
     * Check if current user is regular user
     */
    isUser(): boolean {
        return this.getRole() === 'user';
    }
}
