import { Component, OnInit, ElementRef, ViewChild, AfterViewInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { SessionService } from '../../services/session.service';
import { SettingsService, AppSettings } from '../../services/settings.service';

declare var h337: any;

@Component({
    selector: 'app-admin-dashboard',
    standalone: true,
    imports: [CommonModule, FormsModule],
    templateUrl: './admin-dashboard.html',
    styleUrls: ['./admin-dashboard.css']
})
export class AdminDashboardComponent implements OnInit {
    sessions: any[] = [];
    selectedSession: any = null;
    heatmapInstance: any;
    isLoadingSession = false;  // Loading indicator

    // Settings state
    appSettings: AppSettings = { use_cnn: false, cnn_model_loaded: false };
    isUpdatingSettings = false;
    settingsError: string | null = null;

    // Pagination
    currentPage = 1;
    pageSize = 12;

    @ViewChild('heatmapContainer') heatmapContainer!: ElementRef;
    @ViewChild('adImage') adImage!: ElementRef;

    constructor(
        private sessionService: SessionService,
        private settingsService: SettingsService,
        private router: Router
    ) { }

    ngOnInit() {
        this.loadSessions();
        this.loadSettings();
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
        
        // Optimistic UI update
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
                // Revert on failure
                this.appSettings.use_cnn = !newValue;
                this.isUpdatingSettings = false;
                
                if (err.status === 400 && err.error?.detail) {
                    this.settingsError = err.error.detail;
                } else {
                    this.settingsError = 'Ayarlar güncellenemedi.';
                }
                
                // Clear error message after 5 seconds
                setTimeout(() => this.settingsError = null, 5000);
            }
        });
    }

    goBack() {
        this.router.navigate(['/main']);
    }

    // Pagination computed properties
    get totalPages(): number {
        return Math.ceil(this.sessions.length / this.pageSize);
    }

    get paginatedSessions(): any[] {
        const start = (this.currentPage - 1) * this.pageSize;
        return this.sessions.slice(start, start + this.pageSize);
    }

    goToPage(page: number) {
        if (page >= 1 && page <= this.totalPages) {
            this.currentPage = page;
        }
    }

    loadSessions() {
        this.sessionService.getSessions().subscribe({
            next: (data) => {
                this.sessions = data.reverse();
                this.currentPage = 1; // Reset to first page
            },
            error: (err) => console.error('Failed to load sessions', err)
        });
    }

    selectSession(session: any) {
        this.isLoadingSession = true;
        this.selectedSession = null;  // Clear previous selection

        // Fetch full session details (list doesn't include heatmap_image, gaze_points)
        this.sessionService.getSession(session._id).subscribe({
            next: (fullSession) => {
                this.selectedSession = fullSession;
                this.isLoadingSession = false;
                // The image load event will trigger rendering
                setTimeout(() => {
                    if (this.adImage && this.adImage.nativeElement.complete) {
                        this.renderHeatmap(fullSession);
                    }
                }, 100);
            },
            error: (err) => {
                console.error('Failed to load session details', err);
                this.isLoadingSession = false;
            }
        });
    }

    onImageLoad() {
        if (this.selectedSession) {
            this.renderHeatmap(this.selectedSession);
        }
    }

    renderHeatmap(session: any) {
        if (!this.heatmapContainer || !this.adImage) return;

        const container = this.heatmapContainer.nativeElement;
        const img = this.adImage.nativeElement;

        // Ensure container matches image dimensions exactly
        container.style.width = `${img.width}px`;
        container.style.height = `${img.height}px`;

        container.innerHTML = ''; // Clear previous

        this.heatmapInstance = h337.create({
            container: container,
            radius: 30,
            maxOpacity: 0.6,
            minOpacity: 0,
            blur: 0.85
        });

        if (session.gaze_points) {
            // Scale based on displayed image size vs recorded session screen size
            const displayWidth = img.width;
            const displayHeight = img.height;

            const recordedWidth = session.screen_info?.screen_width || window.innerWidth;
            const recordedHeight = session.screen_info?.screen_height || window.innerHeight;

            const scaleX = displayWidth / recordedWidth;
            const scaleY = displayHeight / recordedHeight;

            const dataPoints = session.gaze_points.map((p: any) => ({
                x: Math.floor(p.x * scaleX),
                y: Math.floor(p.y * scaleY),
                value: 1
            }));

            this.heatmapInstance.setData({
                max: 5,
                data: dataPoints
            });
        }
    }

    // Helper for Object.keys in template
    objectKeys(obj: any): string[] {
        return obj ? Object.keys(obj) : [];
    }

    // Modal state
    showDeleteModal = false;
    sessionToDelete: string | null = null;

    initiateDelete(sessionId: string, event: Event) {
        event.stopPropagation();
        this.sessionToDelete = sessionId;
        this.showDeleteModal = true;
    }

    cancelDelete() {
        this.showDeleteModal = false;
        this.sessionToDelete = null;
    }

    confirmDelete() {
        if (!this.sessionToDelete) return;

        const sessionId = this.sessionToDelete;
        this.sessionService.deleteSession(sessionId).subscribe({
            next: () => {
                this.sessions = this.sessions.filter(s => s._id !== sessionId);
                if (this.selectedSession && this.selectedSession._id === sessionId) {
                    this.selectedSession = null;
                    this.heatmapInstance = null;
                }
                this.cancelDelete(); // Close modal
            },
            error: (err) => {
                console.error('Failed to delete session', err);
                this.cancelDelete();
            }
        });
    }
}
