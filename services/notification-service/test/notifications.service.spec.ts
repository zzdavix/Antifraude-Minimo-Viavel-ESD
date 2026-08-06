import { Test, TestingModule } from '@nestjs/testing';
import { NotificationsService } from '../src/notifications/notifications.service';

describe('NotificationsService', () => {
  let service: NotificationsService;

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [NotificationsService],
    }).compile();

    service = module.get<NotificationsService>(NotificationsService);
  });

  it('creates and stores a notification', () => {
    const notification = service.create({
      type: 'QUARANTINE_ALERT',
      player_id: 'player_1',
      case_id: 'case_1',
      message: 'bloqueado',
    });

    expect(notification.notification_id).toBeDefined();
    expect(notification.status).toBe('SENT');
    expect(service.findByPlayer('player_1')).toHaveLength(1);
  });

  it('filters notifications by player_id', () => {
    service.create({ type: 'QUARANTINE_ALERT', player_id: 'player_1', case_id: 'c1', message: 'm1' });
    service.create({ type: 'MANUAL_REVIEW_REQUIRED', player_id: 'player_2', case_id: 'c2', message: 'm2' });

    expect(service.findByPlayer('player_2')).toHaveLength(1);
    expect(service.findByPlayer()).toHaveLength(2);
  });
});
