import { Injectable, Inject, PLATFORM_ID } from '@angular/core';
import { Router, CanActivate, ActivatedRouteSnapshot, RouterStateSnapshot } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { isPlatformBrowser } from '@angular/common';

@Injectable({
    providedIn: 'root'
})
export class AuthGuard implements CanActivate {
    constructor(
        private authService: AuthService,
        private router: Router,
        @Inject(PLATFORM_ID) private platformId: Object
    ) { }

    canActivate(
        route: ActivatedRouteSnapshot,
        state: RouterStateSnapshot
    ): boolean {
        if (!isPlatformBrowser(this.platformId)) {
            return false;
        }

        // Check if user is authenticated
        if (this.authService.isAuthenticated()) {
            return true;
        }

        // Special case: calibration and heatmap can auto-assign 'user' role
        const path = route.routeConfig?.path;
        if (path === 'calibration' || path === 'heatmap') {
            // Auto-assign user role
            if (isPlatformBrowser(this.platformId)) {
                localStorage.setItem('userRole', 'user');
                console.log('✅ Auto-assigned user role for', path);
            }
            return true;
        }

        // Not authenticated, redirect to login
        this.router.navigate(['/login']);
        return false;
    }
}
