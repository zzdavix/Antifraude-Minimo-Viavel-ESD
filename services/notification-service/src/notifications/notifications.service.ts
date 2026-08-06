import { Injectable } from '@nestjs/common';
import { randomUUID } from 'crypto';
import { CreateNotificationDto } from './dto/create-notification.dto';

export interface Notification extends CreateNotificationDto {
  notification_id: string;
  status: 'SENT';
  received_at: string;
}

@Injectable()
export class NotificationsService {
  private readonly notifications: Notification[] = [];

  create(dto: CreateNotificationDto): Notification {
    const notification: Notification = {
      ...dto,
      notification_id: randomUUID(),
      status: 'SENT',
      received_at: new Date().toISOString(),
    };
    this.notifications.push(notification);
    console.log(
      `[notification-service] ${notification.type} -> ${notification.player_id}: ${notification.message}`,
    );
    return notification;
  }

  findByPlayer(playerId?: string): Notification[] {
    if (!playerId) {
      return this.notifications;
    }
    return this.notifications.filter((n) => n.player_id === playerId);
  }
}
