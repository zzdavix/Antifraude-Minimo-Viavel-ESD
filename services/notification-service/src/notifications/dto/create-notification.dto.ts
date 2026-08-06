import { IsIn, IsOptional, IsString } from 'class-validator';

export class CreateNotificationDto {
  @IsIn(['QUARANTINE_ALERT', 'MANUAL_REVIEW_REQUIRED'])
  type: 'QUARANTINE_ALERT' | 'MANUAL_REVIEW_REQUIRED';

  @IsString()
  player_id: string;

  @IsString()
  case_id: string;

  @IsString()
  message: string;

  @IsOptional()
  @IsString()
  occurred_at?: string;
}
