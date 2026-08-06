import { Body, Controller, Get, HttpCode, Post, Query } from '@nestjs/common';
import { CreateNotificationDto } from './dto/create-notification.dto';
import { Notification, NotificationsService } from './notifications.service';

@Controller('api/v1/notifications')
export class NotificationsController {
  constructor(private readonly notificationsService: NotificationsService) {}

  @Post()
  @HttpCode(201)
  create(@Body() dto: CreateNotificationDto): Notification {
    return this.notificationsService.create(dto);
  }

  @Get()
  findAll(@Query('player_id') playerId?: string): Notification[] {
    return this.notificationsService.findByPlayer(playerId);
  }
}
