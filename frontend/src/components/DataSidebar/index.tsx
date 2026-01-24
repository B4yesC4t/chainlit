import {
  Plus,
  Trash2,
  Edit2,
  Check,
  X,
  User,
  Calendar,
  Phone,
  Mail,
  MapPin,
  Clock
} from 'lucide-react';
import * as React from 'react';
import { useRecoilState } from 'recoil';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader
} from '@/components/ui/sidebar';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter
} from '@/components/ui/dialog';

import {
  ContactItem,
  ScheduleItem,
  contactListState,
  scheduleListState,
  generateId
} from '@/state/appData';

// Contact Card Component
interface ContactCardProps {
  contact: ContactItem;
  onEdit: (contact: ContactItem) => void;
  onDelete: (id: string) => void;
}

const ContactCard = ({ contact, onEdit, onDelete }: ContactCardProps) => {
  return (
    <Card className="mb-2">
      <CardContent className="p-3">
        <div className="flex justify-between items-start">
          <div className="flex-1 min-w-0">
            <p className="font-medium text-sm truncate">{contact.name}</p>
            {contact.phone && (
              <p className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
                <Phone className="h-3 w-3" />
                {contact.phone}
              </p>
            )}
            {contact.email && (
              <p className="text-xs text-muted-foreground flex items-center gap-1">
                <Mail className="h-3 w-3" />
                <span className="truncate">{contact.email}</span>
              </p>
            )}
            {contact.company && (
              <p className="text-xs text-muted-foreground mt-1">{contact.company}</p>
            )}
          </div>
          <div className="flex gap-1 shrink-0 ml-2">
            <Button
              size="icon"
              variant="ghost"
              className="h-6 w-6"
              onClick={() => onEdit(contact)}
            >
              <Edit2 className="h-3 w-3" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              className="h-6 w-6 text-destructive"
              onClick={() => onDelete(contact.id)}
            >
              <Trash2 className="h-3 w-3" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

// Schedule Card Component
interface ScheduleCardProps {
  schedule: ScheduleItem;
  onEdit: (schedule: ScheduleItem) => void;
  onDelete: (id: string) => void;
}

const ScheduleCard = ({ schedule, onEdit, onDelete }: ScheduleCardProps) => {
  const formatTime = (time?: string) => {
    if (!time) return '';
    try {
      return new Date(time).toLocaleString('zh-CN', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return time;
    }
  };

  return (
    <Card className="mb-2">
      <CardContent className="p-3">
        <div className="flex justify-between items-start">
          <div className="flex-1 min-w-0">
            <p className="font-medium text-sm truncate">{schedule.title}</p>
            {(schedule.startTime || schedule.rawTimeText) && (
              <p className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
                <Clock className="h-3 w-3" />
                {formatTime(schedule.startTime) || schedule.rawTimeText}
              </p>
            )}
            {schedule.location && (
              <p className="text-xs text-muted-foreground flex items-center gap-1">
                <MapPin className="h-3 w-3" />
                <span className="truncate">{schedule.location}</span>
              </p>
            )}
            {schedule.description && (
              <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                {schedule.description}
              </p>
            )}
          </div>
          <div className="flex gap-1 shrink-0 ml-2">
            <Button
              size="icon"
              variant="ghost"
              className="h-6 w-6"
              onClick={() => onEdit(schedule)}
            >
              <Edit2 className="h-3 w-3" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              className="h-6 w-6 text-destructive"
              onClick={() => onDelete(schedule.id)}
            >
              <Trash2 className="h-3 w-3" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

// Contact Edit Dialog
interface ContactDialogProps {
  open: boolean;
  contact: ContactItem | null;
  onClose: () => void;
  onSave: (contact: ContactItem) => void;
}

const ContactDialog = ({ open, contact, onClose, onSave }: ContactDialogProps) => {
  const [formData, setFormData] = React.useState<Partial<ContactItem>>({});

  React.useEffect(() => {
    if (contact) {
      setFormData(contact);
    } else {
      setFormData({ name: '' });
    }
  }, [contact, open]);

  const handleSave = () => {
    if (formData.name?.trim()) {
      onSave({
        id: contact?.id || generateId(),
        name: formData.name.trim(),
        phone: formData.phone,
        email: formData.email,
        company: formData.company,
        title: formData.title,
        notes: formData.notes
      });
      onClose();
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{contact ? '编辑联系人' : '添加联系人'}</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          <div className="grid gap-2">
            <Label htmlFor="name">姓名 *</Label>
            <Input
              id="name"
              value={formData.name || ''}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="phone">电话</Label>
            <Input
              id="phone"
              value={formData.phone || ''}
              onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="email">邮箱</Label>
            <Input
              id="email"
              type="email"
              value={formData.email || ''}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="company">公司</Label>
            <Input
              id="company"
              value={formData.company || ''}
              onChange={(e) => setFormData({ ...formData, company: e.target.value })}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            取消
          </Button>
          <Button onClick={handleSave}>保存</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// Schedule Edit Dialog
interface ScheduleDialogProps {
  open: boolean;
  schedule: ScheduleItem | null;
  onClose: () => void;
  onSave: (schedule: ScheduleItem) => void;
}

const ScheduleDialog = ({ open, schedule, onClose, onSave }: ScheduleDialogProps) => {
  const [formData, setFormData] = React.useState<Partial<ScheduleItem>>({});

  React.useEffect(() => {
    if (schedule) {
      setFormData(schedule);
    } else {
      setFormData({ title: '' });
    }
  }, [schedule, open]);

  const handleSave = () => {
    if (formData.title?.trim()) {
      onSave({
        id: schedule?.id || generateId(),
        title: formData.title.trim(),
        startTime: formData.startTime,
        endTime: formData.endTime,
        location: formData.location,
        description: formData.description,
        rawTimeText: formData.rawTimeText
      });
      onClose();
    }
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{schedule ? '编辑日程' : '添加日程'}</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          <div className="grid gap-2">
            <Label htmlFor="title">标题 *</Label>
            <Input
              id="title"
              value={formData.title || ''}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="startTime">开始时间</Label>
            <Input
              id="startTime"
              type="datetime-local"
              value={formData.startTime?.slice(0, 16) || ''}
              onChange={(e) => setFormData({ ...formData, startTime: e.target.value })}
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="location">地点</Label>
            <Input
              id="location"
              value={formData.location || ''}
              onChange={(e) => setFormData({ ...formData, location: e.target.value })}
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="description">描述</Label>
            <Input
              id="description"
              value={formData.description || ''}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            取消
          </Button>
          <Button onClick={handleSave}>保存</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

export default function DataSidebar() {
  const [contacts, setContacts] = useRecoilState(contactListState);
  const [schedules, setSchedules] = useRecoilState(scheduleListState);

  const [contactDialogOpen, setContactDialogOpen] = React.useState(false);
  const [scheduleDialogOpen, setScheduleDialogOpen] = React.useState(false);
  const [editingContact, setEditingContact] = React.useState<ContactItem | null>(null);
  const [editingSchedule, setEditingSchedule] = React.useState<ScheduleItem | null>(null);

  // Contact handlers
  const handleAddContact = () => {
    setEditingContact(null);
    setContactDialogOpen(true);
  };

  const handleEditContact = (contact: ContactItem) => {
    setEditingContact(contact);
    setContactDialogOpen(true);
  };

  const handleSaveContact = (contact: ContactItem) => {
    if (editingContact) {
      setContacts(contacts.map((c) => (c.id === contact.id ? contact : c)));
    } else {
      setContacts([contact, ...contacts]);
    }
  };

  const handleDeleteContact = (id: string) => {
    setContacts(contacts.filter((c) => c.id !== id));
  };

  // Schedule handlers
  const handleAddSchedule = () => {
    setEditingSchedule(null);
    setScheduleDialogOpen(true);
  };

  const handleEditSchedule = (schedule: ScheduleItem) => {
    setEditingSchedule(schedule);
    setScheduleDialogOpen(true);
  };

  const handleSaveSchedule = (schedule: ScheduleItem) => {
    if (editingSchedule) {
      setSchedules(schedules.map((s) => (s.id === schedule.id ? schedule : s)));
    } else {
      setSchedules([schedule, ...schedules]);
    }
  };

  const handleDeleteSchedule = (id: string) => {
    setSchedules(schedules.filter((s) => s.id !== id));
  };

  return (
    <>
      <Sidebar side="right" variant="sidebar" collapsible="none" className="border-l w-72">
        <SidebarHeader className="py-3 px-3">
          <h2 className="text-lg font-semibold">数据管理</h2>
        </SidebarHeader>

        <SidebarContent className="px-2">
          <Tabs defaultValue="contacts" className="w-full">
            <TabsList className="w-full">
              <TabsTrigger value="contacts" className="flex-1">
                <User className="h-4 w-4 mr-1" />
                联系人
              </TabsTrigger>
              <TabsTrigger value="schedules" className="flex-1">
                <Calendar className="h-4 w-4 mr-1" />
                日程
              </TabsTrigger>
            </TabsList>

            <TabsContent value="contacts" className="mt-2">
              <div className="flex justify-between items-center mb-2 px-1">
                <span className="text-sm text-muted-foreground">
                  共 {contacts.length} 个联系人
                </span>
                <Button size="sm" variant="outline" onClick={handleAddContact}>
                  <Plus className="h-3 w-3 mr-1" />
                  添加
                </Button>
              </div>
              <div className="space-y-1">
                {contacts.map((contact) => (
                  <ContactCard
                    key={contact.id}
                    contact={contact}
                    onEdit={handleEditContact}
                    onDelete={handleDeleteContact}
                  />
                ))}
                {contacts.length === 0 && (
                  <div className="text-center text-muted-foreground py-8">
                    <User className="h-8 w-8 mx-auto mb-2 opacity-50" />
                    <p className="text-sm">暂无联系人</p>
                    <p className="text-xs mt-1">通过对话提取或手动添加</p>
                  </div>
                )}
              </div>
            </TabsContent>

            <TabsContent value="schedules" className="mt-2">
              <div className="flex justify-between items-center mb-2 px-1">
                <span className="text-sm text-muted-foreground">
                  共 {schedules.length} 个日程
                </span>
                <Button size="sm" variant="outline" onClick={handleAddSchedule}>
                  <Plus className="h-3 w-3 mr-1" />
                  添加
                </Button>
              </div>
              <div className="space-y-1">
                {schedules.map((schedule) => (
                  <ScheduleCard
                    key={schedule.id}
                    schedule={schedule}
                    onEdit={handleEditSchedule}
                    onDelete={handleDeleteSchedule}
                  />
                ))}
                {schedules.length === 0 && (
                  <div className="text-center text-muted-foreground py-8">
                    <Calendar className="h-8 w-8 mx-auto mb-2 opacity-50" />
                    <p className="text-sm">暂无日程</p>
                    <p className="text-xs mt-1">通过对话提取或手动添加</p>
                  </div>
                )}
              </div>
            </TabsContent>
          </Tabs>
        </SidebarContent>
      </Sidebar>

      <ContactDialog
        open={contactDialogOpen}
        contact={editingContact}
        onClose={() => setContactDialogOpen(false)}
        onSave={handleSaveContact}
      />

      <ScheduleDialog
        open={scheduleDialogOpen}
        schedule={editingSchedule}
        onClose={() => setScheduleDialogOpen(false)}
        onSave={handleSaveSchedule}
      />
    </>
  );
}
