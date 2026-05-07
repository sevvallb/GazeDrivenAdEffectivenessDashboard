import { Component, OnInit, Inject, PLATFORM_ID } from '@angular/core';
import { Router } from '@angular/router';
import { isPlatformBrowser, CommonModule } from '@angular/common';
import { AuthService } from '../../services/auth.service';
import { SettingsService, AppSettings } from '../../services/settings.service';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-main',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './main.html',
  styleUrls: ['./main.css']
})
export class Main implements OnInit {
  isCalibrated = false;
  userRole = '';

  // Settings
  appSettings: AppSettings = { use_cnn: false, cnn_model_loaded: false };
  isUpdatingSettings = false;
  settingsError: string | null = null;

  constructor(
    private router: Router,
    private authService: AuthService,
    private settingsService: SettingsService,
    @Inject(PLATFORM_ID) private platformId: Object
  ) { }

  ngOnInit() {
    if (isPlatformBrowser(this.platformId)) {
      this.isCalibrated =
        typeof sessionStorage !== 'undefined' &&
        sessionStorage.getItem('calibrated') === 'true';

      this.userRole = this.authService.getRole();
      
      if (this.isAdmin()) {
        this.loadSettings();
      }
    } else {
      this.isCalibrated = false;
    }
  }

  loadSettings() {
    this.settingsService.getSettings().subscribe({
      next: (settings) => {
        this.appSettings = settings;
      },
      error: (err) => console.error('Failed to load settings', err)
    });
  }

  toggleCnn(event: any) {
    const newValue = event.target.checked;
    this.appSettings.use_cnn = newValue;
    this.isUpdatingSettings = true;
    this.settingsError = null;

    this.settingsService.updateSettings({ use_cnn: newValue }).subscribe({
      next: (settings) => {
        this.appSettings = settings;
        this.isUpdatingSettings = false;
      },
      error: (err) => {
        console.error('Failed to update settings', err);
        this.appSettings.use_cnn = !newValue;
        this.isUpdatingSettings = false;
        this.settingsError = err.status === 400 && err.error?.detail ? err.error.detail : 'Failed to update settings';
        setTimeout(() => (this.settingsError = null), 5000);
      }
    });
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
