import { Component, AfterViewInit, Inject, PLATFORM_ID, NgZone } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { Router } from '@angular/router';

declare var webgazer: any;
declare var h337: any;
declare var PopUpInstruction: any;
declare var docLoad: any;
declare var calPointClick: any;
declare var ClearCalibration: any;

@Component({
  selector: 'app-calibration',
  standalone: true,
  templateUrl: './calibration.html',
  styleUrls: ['./calibration.css']
})
export class CalibrationComponent implements AfterViewInit {
  private heatmapInstance: any;
  timerRef: any;

  constructor(
    @Inject(PLATFORM_ID) private platformId: Object,
    private router: Router,
    private zone: NgZone
  ) { }

  ngAfterViewInit(): void {
    if (isPlatformBrowser(this.platformId)) {
      // Listen for calibration complete event
      window.addEventListener('calibrationComplete', () => {
        console.log('✅ Calibration complete event received');

        // Ensure user role is set
        localStorage.setItem('userRole', 'user');
        console.log('✅ User role set to: user');

        // Navigate to main
        this.zone.run(() => {
          console.log('🔁 Navigating to /main...');
          this.router.navigate(['/main']);
        });
      });

      // Load precision scripts first, then calibration
      Promise.all([
        this.loadScript('/js/precision_store_points.js'),
        this.loadScript('/js/precision_calculation.js')
      ]).then(() => {
        return this.loadScript('/js/calibration.js');
      }).then(() => {
        console.log('✅ All calibration scripts loaded.');

        // Manually set up click listeners (docLoad won't fire in SPA)
        document.querySelectorAll('.Calibration').forEach((i: any) => {
          i.addEventListener('click', () => {
            calPointClick(i);
          });
        });

        // Start WebGazer then show calibration
        this.startWebgazer().catch((err: any) => {
          console.error('❌ WebGazer start failed:', err);
          // Still show calibration points even if webgazer fails
          PopUpInstruction();
        });
      }).catch((err) => console.error('❌ Failed to load scripts:', err));
    }
  }

  private loadScript(src: string): Promise<void> {
    return new Promise((resolve, reject) => {
      const existing = document.querySelector(`script[src="${src}"]`);
      if (existing) {
        existing.remove(); // remove old one first
      }
      const script = document.createElement('script');
      script.src = src;
      script.async = true;
      script.onload = () => resolve();
      script.onerror = () => reject(src);
      document.body.appendChild(script);
    });
  }

  ngOnDestroy() {
    console.log('Calibration destroyed, removing listeners');

    if (isPlatformBrowser(this.platformId)) {
      const resizeFn = (window as any).resizeCanvas;
      if (resizeFn) {
        window.removeEventListener('resize', resizeFn);
      }

      // Stop WebGazer on component destroy
      if (typeof webgazer !== 'undefined') {
        try {
          webgazer.end();
        } catch (err) {
          console.error('Error stopping WebGazer:', err);
        }
      }
    }
  }



  async startWebgazer(): Promise<void> {
    await webgazer
      .setRegression('ridge')
      .setGazeListener(function (data: any, clock: any) {
        // gaze listener - needed for calibration data collection
      })
      .saveDataAcrossSessions(true)
      .begin();

    webgazer.showVideoPreview(true)
      .showPredictionPoints(true)
      .showFaceOverlay(true)
      .showFaceFeedbackBox(true);

    // Set up the main canvas
    var canvas = document.getElementById('plotting_canvas') as HTMLCanvasElement;
    if (canvas) {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      canvas.style.position = 'fixed';
    }

    PopUpInstruction();
  }

  startHeatmap(): void {
    const container = document.getElementById('heatmapContainer');
    if (!container) return;

    this.heatmapInstance = h337.create({
      container,
      radius: 30,
      maxOpacity: 0.6,
      minOpacity: 0,
      blur: 0.85
    });

    webgazer.setGazeListener((data: any) => {
      if (data) this.heatmapInstance.addData({ x: data.x, y: data.y, value: 1 });
    });
  }

  cancel(): void {
    console.log('🛑 Cancel clicked, stopping WebGazer and returning to main.');
    clearTimeout(this.timerRef);

    // Stop WebGazer
    if (typeof webgazer !== 'undefined') {
      try {
        webgazer.end();
      } catch (err) {
        console.error('⚠️ Error stopping WebGazer:', err);
      }
    }

    // Navigate to main page
    this.router.navigate(['/main']);
  }
}
