import { Module } from '@nestjs/common';
import { NotificationsModule } from './notifications/notifications.module';
import { HealthModule } from './health/health.module';

@Module({
  imports: [NotificationsModule, HealthModule],
})
export class AppModule {}
