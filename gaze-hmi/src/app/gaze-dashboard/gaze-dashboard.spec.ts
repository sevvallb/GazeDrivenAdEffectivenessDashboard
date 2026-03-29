import { ComponentFixture, TestBed } from '@angular/core/testing';

import { GazeDashboard } from './gaze-dashboard';

describe('GazeDashboard', () => {
  let component: GazeDashboard;
  let fixture: ComponentFixture<GazeDashboard>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [GazeDashboard]
    })
    .compileComponents();

    fixture = TestBed.createComponent(GazeDashboard);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
