import { Component, OnInit, Inject, PLATFORM_ID } from '@angular/core';
import { Router } from '@angular/router';
import { isPlatformBrowser, CommonModule } from '@angular/common';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-main',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './main.html',
  styleUrls: ['./main.css']
})
export class Main implements OnInit {
  isCalibrated = false;
  userRole = '';

  constructor(
    private router: Router,
    private authService: AuthService,
    @Inject(PLATFORM_ID) private platformId: Object
  ) { }

  ngOnInit() {
    if (isPlatformBrowser(this.platformId)) {
      this.isCalibrated =
        typeof sessionStorage !== 'undefined' &&
        sessionStorage.getItem('calibrated') === 'true';

      this.userRole = this.authService.getRole();
    } else {
      this.isCalibrated = false;
    }
  }

  isAdmin(): boolean {
    return this.authService.isAdmin();
  }

  goToCalibration() {
    this.router.navigate(['/calibration']);
  }

  goToHeatmap() {
    if (this.isCalibrated) {
      this.router.navigate(['/heatmap']);
    } else {
      alert('⚠️ You need to calibrate your camera first.');
    }
  }

  logout() {
    this.authService.logout();
  }

  showInfo(msg: string) {
    alert(msg);
  }

  goToDashboard() {
    this.router.navigate(['/admin']);
  }

  goToRoiEditor() {
    this.router.navigate(['/roi-editor']);
  }

  goToMl() {
    this.router.navigate(['/ml']);
  }
}
