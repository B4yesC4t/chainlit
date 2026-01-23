import { Card, CardContent, CardHeader, CardTitle, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Calendar, Clock, MapPin, Users, Bell, CheckCircle, Edit2 } from 'lucide-react';

const { useState } = React;

function ScheduleCard() {
  const [confirmed, setConfirmed] = useState(false);
  const schedule = props.data || {};

  const formatTime = (timeStr) => {
    if (!timeStr) return null;
    try {
      const date = new Date(timeStr);
      return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return timeStr;
    }
  };

  const getPriorityColor = (priority) => {
    switch (priority?.toLowerCase()) {
      case 'high':
        return 'bg-red-100 text-red-800 border-red-200';
      case 'medium':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'low':
        return 'bg-green-100 text-green-800 border-green-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const handleConfirm = () => {
    setConfirmed(true);
    sendUserMessage(`确认日程：${schedule.title}`);
  };

  const handleEdit = () => {
    sendUserMessage(`修改日程：${schedule.title}，请告诉我需要修改什么`);
  };

  return (
    <Card className="w-full max-w-md border-l-4 border-l-blue-500 shadow-md hover:shadow-lg transition-shadow">
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between">
          <CardTitle className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Calendar className="h-5 w-5 text-blue-500" />
            {schedule.title || '未命名日程'}
          </CardTitle>
          {schedule.priority && (
            <Badge className={`${getPriorityColor(schedule.priority)} text-xs`}>
              {schedule.priority === 'high' ? '高优先级' :
               schedule.priority === 'medium' ? '中优先级' : '低优先级'}
            </Badge>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-3 pt-2">
        {/* 时间 */}
        {(schedule.start_time || schedule.raw_time_text) && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Clock className="h-4 w-4 text-gray-400" />
            <span>
              {formatTime(schedule.start_time) || schedule.raw_time_text}
              {schedule.end_time && ` - ${formatTime(schedule.end_time)}`}
            </span>
          </div>
        )}

        {/* 地点 */}
        {schedule.location && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <MapPin className="h-4 w-4 text-gray-400" />
            <span>{schedule.location}</span>
          </div>
        )}

        {/* 参与者 */}
        {schedule.participants && schedule.participants.length > 0 && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Users className="h-4 w-4 text-gray-400" />
            <span>{schedule.participants.join(', ')}</span>
          </div>
        )}

        {/* 提醒 */}
        {schedule.reminder_minutes && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Bell className="h-4 w-4 text-gray-400" />
            <span>提前 {schedule.reminder_minutes} 分钟提醒</span>
          </div>
        )}

        {/* 描述 */}
        {schedule.description && (
          <p className="text-sm text-gray-500 mt-2 pt-2 border-t">
            {schedule.description}
          </p>
        )}
      </CardContent>

      <CardFooter className="flex gap-2 pt-2">
        {!confirmed ? (
          <>
            <Button
              size="sm"
              onClick={handleConfirm}
              className="flex-1 bg-blue-500 hover:bg-blue-600"
            >
              <CheckCircle className="h-4 w-4 mr-1" />
              确认
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={handleEdit}
              className="flex-1"
            >
              <Edit2 className="h-4 w-4 mr-1" />
              修改
            </Button>
          </>
        ) : (
          <div className="flex items-center gap-2 text-green-600 w-full justify-center">
            <CheckCircle className="h-5 w-5" />
            <span className="font-medium">已确认</span>
          </div>
        )}
      </CardFooter>
    </Card>
  );
}

export default <ScheduleCard />;
