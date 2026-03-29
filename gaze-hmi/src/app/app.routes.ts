import { Routes } from '@angular/router';
import { LoginComponent } from './pages/login/login';
import { Main } from './pages/main/main';
import { CalibrationComponent } from './pages/calibration/calibration';
import { HeatmapComponent } from './pages/heatmap/heatmap';
import { AdminDashboardComponent } from './pages/admin-dashboard/admin-dashboard';
import { RoiEditorComponent } from './pages/roi-editor/roi-editor';
import { Ml } from './pages/ml/ml';
import { AuthGuard } from './guards/auth.guard';
import { AdminGuard } from './guards/admin.guard';

export const routes: Routes = [
  { path: '', redirectTo: '/login', pathMatch: 'full' },
  { path: 'login', component: LoginComponent },
  { path: 'main', component: Main, canActivate: [AuthGuard] },
  { path: 'calibration', component: CalibrationComponent },
  { path: 'heatmap', component: HeatmapComponent, canActivate: [AuthGuard] },
  { path: 'admin', component: AdminDashboardComponent, canActivate: [AuthGuard] },
  { path: 'roi-editor', component: RoiEditorComponent, canActivate: [AuthGuard, AdminGuard] },
  { path: 'ml', component: Ml, canActivate: [AuthGuard, AdminGuard] },
  { path: '**', redirectTo: '/login' }
];
