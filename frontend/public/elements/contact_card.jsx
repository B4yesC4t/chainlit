import { Card, CardContent, CardHeader, CardTitle, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { User, Phone, Mail, Building2, Briefcase, MapPin, CheckCircle, Edit2 } from 'lucide-react';

const { useState } = React;

function ContactCard() {
  const [confirmed, setConfirmed] = useState(false);
  const contact = props.data || {};

  const getInitials = (name) => {
    if (!name) return '?';
    const parts = name.split(' ');
    if (parts.length >= 2) {
      return parts[0][0] + parts[1][0];
    }
    return name.slice(0, 2).toUpperCase();
  };

  const getAvatarColor = (name) => {
    const colors = [
      'bg-blue-500',
      'bg-green-500',
      'bg-purple-500',
      'bg-orange-500',
      'bg-pink-500',
      'bg-teal-500',
    ];
    if (!name) return colors[0];
    const index = name.charCodeAt(0) % colors.length;
    return colors[index];
  };

  const handleConfirm = () => {
    setConfirmed(true);
    sendUserMessage(`确认联系人：${contact.name}`);
  };

  const handleEdit = () => {
    sendUserMessage(`修改联系人：${contact.name}，请告诉我需要修改什么`);
  };

  return (
    <Card className="w-full max-w-md border-l-4 border-l-green-500 shadow-md hover:shadow-lg transition-shadow">
      <CardHeader className="pb-2">
        <div className="flex items-center gap-3">
          <Avatar className={`h-12 w-12 ${getAvatarColor(contact.name)}`}>
            <AvatarFallback className="text-white font-semibold">
              {getInitials(contact.name)}
            </AvatarFallback>
          </Avatar>
          <div className="flex-1">
            <CardTitle className="text-lg font-semibold text-gray-900">
              {contact.name || '未命名联系人'}
            </CardTitle>
            {contact.title && contact.company && (
              <p className="text-sm text-gray-500">
                {contact.title} @ {contact.company}
              </p>
            )}
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-2 pt-2">
        {/* 电话 */}
        {contact.phone && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Phone className="h-4 w-4 text-gray-400" />
            <a href={`tel:${contact.phone}`} className="hover:text-blue-500 hover:underline">
              {contact.phone}
            </a>
          </div>
        )}

        {/* 邮箱 */}
        {contact.email && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Mail className="h-4 w-4 text-gray-400" />
            <a href={`mailto:${contact.email}`} className="hover:text-blue-500 hover:underline">
              {contact.email}
            </a>
          </div>
        )}

        {/* 公司 */}
        {contact.company && !contact.title && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Building2 className="h-4 w-4 text-gray-400" />
            <span>{contact.company}</span>
          </div>
        )}

        {/* 部门 */}
        {contact.department && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Briefcase className="h-4 w-4 text-gray-400" />
            <span>{contact.department}</span>
          </div>
        )}

        {/* 地址 */}
        {contact.address && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <MapPin className="h-4 w-4 text-gray-400" />
            <span>{contact.address}</span>
          </div>
        )}

        {/* 备注 */}
        {contact.notes && (
          <p className="text-sm text-gray-500 mt-2 pt-2 border-t italic">
            {contact.notes}
          </p>
        )}
      </CardContent>

      <CardFooter className="flex gap-2 pt-2">
        {!confirmed ? (
          <>
            <Button
              size="sm"
              onClick={handleConfirm}
              className="flex-1 bg-green-500 hover:bg-green-600"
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

export default <ContactCard />;
