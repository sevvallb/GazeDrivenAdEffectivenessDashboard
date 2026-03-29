import { ComponentFixture, TestBed } from '@angular/core/testing';

import { Ml } from './ml';

describe('Ml', () => {
  let component: Ml;
  let fixture: ComponentFixture<Ml>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Ml]
    })
    .compileComponents();

    fixture = TestBed.createComponent(Ml);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
