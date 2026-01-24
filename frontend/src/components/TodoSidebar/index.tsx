import { Plus, Trash2, Check, X, Edit2 } from 'lucide-react';
import * as React from 'react';
import { useRecoilState } from 'recoil';

import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import { Input } from '@/components/ui/input';
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupAction,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader
} from '@/components/ui/sidebar';

import { TodoItem, todoListState, generateId } from '@/state/appData';

interface TodoCardProps {
  todo: TodoItem;
  onToggle: (id: string) => void;
  onDelete: (id: string) => void;
  onEdit: (id: string, title: string) => void;
}

const TodoCard = ({ todo, onToggle, onDelete, onEdit }: TodoCardProps) => {
  const [isEditing, setIsEditing] = React.useState(false);
  const [editTitle, setEditTitle] = React.useState(todo.title);

  const handleSave = () => {
    if (editTitle.trim()) {
      onEdit(todo.id, editTitle.trim());
    }
    setIsEditing(false);
  };

  const handleCancel = () => {
    setEditTitle(todo.title);
    setIsEditing(false);
  };

  return (
    <Card className="mb-2">
      <CardContent className="p-3">
        <div className="flex items-start gap-2">
          <Checkbox
            checked={todo.completed}
            onCheckedChange={() => onToggle(todo.id)}
            className="mt-1"
          />
          <div className="flex-1 min-w-0">
            {isEditing ? (
              <div className="flex gap-1">
                <Input
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') handleSave();
                    if (e.key === 'Escape') handleCancel();
                  }}
                  className="h-7 text-sm"
                  autoFocus
                />
                <Button size="icon" variant="ghost" className="h-7 w-7" onClick={handleSave}>
                  <Check className="h-3 w-3" />
                </Button>
                <Button size="icon" variant="ghost" className="h-7 w-7" onClick={handleCancel}>
                  <X className="h-3 w-3" />
                </Button>
              </div>
            ) : (
              <p
                className={`text-sm break-words ${
                  todo.completed ? 'line-through text-muted-foreground' : ''
                }`}
              >
                {todo.title}
              </p>
            )}
          </div>
          {!isEditing && (
            <div className="flex gap-1 shrink-0">
              <Button
                size="icon"
                variant="ghost"
                className="h-6 w-6"
                onClick={() => setIsEditing(true)}
              >
                <Edit2 className="h-3 w-3" />
              </Button>
              <Button
                size="icon"
                variant="ghost"
                className="h-6 w-6 text-destructive"
                onClick={() => onDelete(todo.id)}
              >
                <Trash2 className="h-3 w-3" />
              </Button>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
};

export default function TodoSidebar() {
  const [todos, setTodos] = useRecoilState(todoListState);
  const [newTodoTitle, setNewTodoTitle] = React.useState('');
  const [isAdding, setIsAdding] = React.useState(false);

  const handleAddTodo = () => {
    if (newTodoTitle.trim()) {
      const newTodo: TodoItem = {
        id: generateId(),
        title: newTodoTitle.trim(),
        completed: false,
        createdAt: new Date().toISOString()
      };
      setTodos([newTodo, ...todos]);
      setNewTodoTitle('');
      setIsAdding(false);
    }
  };

  const handleToggleTodo = (id: string) => {
    setTodos(
      todos.map((todo) =>
        todo.id === id ? { ...todo, completed: !todo.completed } : todo
      )
    );
  };

  const handleDeleteTodo = (id: string) => {
    setTodos(todos.filter((todo) => todo.id !== id));
  };

  const handleEditTodo = (id: string, title: string) => {
    setTodos(
      todos.map((todo) => (todo.id === id ? { ...todo, title } : todo))
    );
  };

  const pendingTodos = todos.filter((t) => !t.completed);
  const completedTodos = todos.filter((t) => t.completed);

  return (
    <Sidebar side="left" variant="sidebar" collapsible="none" className="border-r w-64">
      <SidebarHeader className="py-3 px-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Todo</h2>
          <Button
            size="icon"
            variant="ghost"
            className="h-7 w-7"
            onClick={() => setIsAdding(true)}
          >
            <Plus className="h-4 w-4" />
          </Button>
        </div>
      </SidebarHeader>

      <SidebarContent className="px-3">
        {isAdding && (
          <Card className="mb-3">
            <CardContent className="p-3">
              <Input
                placeholder="输入待办事项..."
                value={newTodoTitle}
                onChange={(e) => setNewTodoTitle(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleAddTodo();
                  if (e.key === 'Escape') {
                    setIsAdding(false);
                    setNewTodoTitle('');
                  }
                }}
                autoFocus
                className="mb-2"
              />
              <div className="flex gap-2 justify-end">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setIsAdding(false);
                    setNewTodoTitle('');
                  }}
                >
                  取消
                </Button>
                <Button size="sm" onClick={handleAddTodo}>
                  添加
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {pendingTodos.length > 0 && (
          <SidebarGroup>
            <SidebarGroupLabel>待办 ({pendingTodos.length})</SidebarGroupLabel>
            <SidebarGroupContent>
              {pendingTodos.map((todo) => (
                <TodoCard
                  key={todo.id}
                  todo={todo}
                  onToggle={handleToggleTodo}
                  onDelete={handleDeleteTodo}
                  onEdit={handleEditTodo}
                />
              ))}
            </SidebarGroupContent>
          </SidebarGroup>
        )}

        {completedTodos.length > 0 && (
          <SidebarGroup>
            <SidebarGroupLabel>已完成 ({completedTodos.length})</SidebarGroupLabel>
            <SidebarGroupContent>
              {completedTodos.map((todo) => (
                <TodoCard
                  key={todo.id}
                  todo={todo}
                  onToggle={handleToggleTodo}
                  onDelete={handleDeleteTodo}
                  onEdit={handleEditTodo}
                />
              ))}
            </SidebarGroupContent>
          </SidebarGroup>
        )}

        {todos.length === 0 && !isAdding && (
          <div className="text-center text-muted-foreground py-8">
            <p className="text-sm">暂无待办事项</p>
            <p className="text-xs mt-1">点击右上角 + 添加</p>
          </div>
        )}
      </SidebarContent>
    </Sidebar>
  );
}
