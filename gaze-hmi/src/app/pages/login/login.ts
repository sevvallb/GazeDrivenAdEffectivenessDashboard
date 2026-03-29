import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../services/auth.service';
import { HttpClientModule } from '@angular/common/http';

@Component({
    selector: 'app-login',
    standalone: true,
    imports: [CommonModule, FormsModule, HttpClientModule],
    templateUrl: './login.html',
    styleUrls: ['./login.css']
})
export class LoginComponent {
    showAdminForm = false;
    username = '';
    password = '';
    errorMessage = '';
    isLoading = false;

    constructor(
        private authService: AuthService,
        private router: Router
    ) { }

    selectUserRole(): void {
        this.authService.loginAsUser();
    }

    selectAdminRole(): void {
        this.showAdminForm = true;
        this.errorMessage = '';
    }

    backToRoleSelection(): void {
        this.showAdminForm = false;
        this.username = '';
        this.password = '';
        this.errorMessage = '';
    }

    loginAsAdmin(): void {
        if (!this.username || !this.password) {
            this.errorMessage = 'Please enter both username and password';
            return;
        }

        this.isLoading = true;
        this.errorMessage = '';

        this.authService.loginAsAdmin(this.username, this.password).subscribe({
            next: (response) => {
                this.isLoading = false;
                console.log('✅ Admin login successful');
                this.router.navigate(['/main']);
            },
            error: (error) => {
                this.isLoading = false;
                console.error('❌ Login failed:', error);
                this.errorMessage = error.error?.detail || 'Login failed. Please check your credentials.';
            }
        });
    }
}
