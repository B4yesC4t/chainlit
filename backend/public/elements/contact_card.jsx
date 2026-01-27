import { Card, CardContent, CardHeader, CardTitle, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { User, Phone, Mail, Building2, Briefcase, MapPin, CheckCircle, X } from 'lucide-react';
import { useRecoilState, useRecoilValue } from 'recoil';
import { contactListState, scheduleListState, generateId } from '@/state/appData';

const { useState } = React;

function ContactCard() {
  const [confirmed, setConfirmed] = useState(false);
  const [cancelled, setCancelled] = useState(false);
  const [isUpdate, setIsUpdate] = useState(false);
  const [contacts, setContacts] = useRecoilState(contactListState);
  const schedules = useRecoilValue(scheduleListState);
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

  const handleConfirm = async () => {
    const contactName = contact.name?.trim().toLowerCase();

    // 查找是否有相同联系人
    const existingIndex = contacts.findIndex(
      (c) => c.name?.trim().toLowerCase() === contactName
    );

    const newContact = {
      id: existingIndex >= 0 ? contacts[existingIndex].id : generateId(),
      name: contact.name || '未命名联系人',
      phone: contact.phone,
      email: contact.email,
      company: contact.company,
      title: contact.title,
      department: contact.department,
      address: contact.address,
      notes: contact.notes,
    };

    let updated = false;
    let updatedContacts;

    if (existingIndex >= 0) {
      updatedContacts = [...contacts];
      updatedContacts[existingIndex] = newContact;
      setContacts(updatedContacts);
      setIsUpdate(true);
      updated = true;
    } else {
      updatedContacts = [newContact, ...contacts];
      setContacts(updatedContacts);
    }

    setConfirmed(true);

    // 调用后端 action，传递完整的上下文数据
    await callAction({
      name: 'confirm_contact',
      payload: {
        confirmed_item: contact,
        updated: updated,
        all_contacts: updatedContacts,
        all_schedules: schedules,
      },
    });
  };

  const handleCancel = () => {
    setCancelled(true);
  };

  if (cancelled) {
    return null;
  }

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
        {contact.phone && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Phone className="h-4 w-4 text-gray-400" />
            <a href={`tel:${contact.phone}`} className="hover:text-blue-500 hover:underline">
              {contact.phone}
            </a>
          </div>
        )}

        {contact.email && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Mail className="h-4 w-4 text-gray-400" />
            <a href={`mailto:${contact.email}`} className="hover:text-blue-500 hover:underline">
              {contact.email}
            </a>
          </div>
        )}

        {contact.company && !contact.title && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Building2 className="h-4 w-4 text-gray-400" />
            <span>{contact.company}</span>
          </div>
        )}

        {contact.department && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <Briefcase className="h-4 w-4 text-gray-400" />
            <span>{contact.department}</span>
          </div>
        )}

        {contact.address && (
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <MapPin className="h-4 w-4 text-gray-400" />
            <span>{contact.address}</span>
          </div>
        )}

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
              onClick={handleCancel}
              className="flex-1"
            >
              <X className="h-4 w-4 mr-1" />
              取消
            </Button>
          </>
        ) : (
          <div className="flex items-center gap-2 text-green-600 w-full justify-center">
            <CheckCircle className="h-5 w-5" />
            <span className="font-medium">{isUpdate ? '已更新联系人' : '已添加联系人'}</span>
          </div>
        )}
      </CardFooter>
    </Card>
  );
}

export default <ContactCard />;
