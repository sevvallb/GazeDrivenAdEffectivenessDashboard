import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface AppSettings {
  use_cnn: boolean;
  cnn_model_loaded?: boolean;
}

@Injectable({
  providedIn: 'root'
})
export class SettingsService {
  private apiUrl = 'http://localhost:8000/api/settings';

  constructor(private http: HttpClient) { }

  getSettings(): Observable<AppSettings> {
    return this.http.get<AppSettings>(this.apiUrl);
  }

  updateSettings(settings: { use_cnn: boolean }): Observable<AppSettings> {
    return this.http.put<AppSettings>(this.apiUrl, settings);
  }
}
