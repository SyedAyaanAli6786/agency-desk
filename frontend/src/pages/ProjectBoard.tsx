import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { tasksAPI, projectsAPI } from '../api';
import { useAuth } from '../AuthContext';
import { ChevronLeft, MessageSquare, Calendar, Lock, X } from 'lucide-react';
import TaskModal from '../components/TaskModal';

const COLUMNS = ['TODO', 'IN_PROGRESS', 'DONE'];

export default function ProjectBoard() {
  const { id } = useParams<{ id: string }>();
  const { role } = useAuth();
  const queryClient = useQueryClient();
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false);
  const [taskTitle, setTaskTitle] = useState('');
  const [taskDesc, setTaskDesc] = useState('');
  const [isInternal, setIsInternal] = useState(false);

  // Fetch projects to get current project name
  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: projectsAPI.getProjects
  });
  const project = projects?.find((p: any) => p.id === id);

  const { data: tasks, isLoading } = useQuery({
    queryKey: ['tasks', id],
    queryFn: () => tasksAPI.getTasks(id!)
  });

  const updateTaskStatus = useMutation({
    mutationFn: ({ taskId, status }: { taskId: string, status: string }) => 
      tasksAPI.updateTask(taskId, { status }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tasks', id] })
  });

  const createTask = useMutation({
    mutationFn: () => tasksAPI.createTask({
      project_id: id,
      title: taskTitle,
      description: taskDesc,
      status: 'TODO',
      priority: 'MEDIUM',
      is_internal: isInternal
    }),
    onSuccess: () => {
      setIsTaskModalOpen(false);
      setTaskTitle('');
      setTaskDesc('');
      setIsInternal(false);
      queryClient.invalidateQueries({ queryKey: ['tasks', id] });
    }
  });

  const handleDragStart = (e: React.DragEvent, taskId: string) => {
    e.dataTransfer.setData('taskId', taskId);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault(); // Necessary to allow dropping
  };

  const handleDrop = (e: React.DragEvent, status: string) => {
    e.preventDefault();
    if (role === 'client_user') return; // Clients can't change status directly
    
    const taskId = e.dataTransfer.getData('taskId');
    if (taskId) {
      updateTaskStatus.mutate({ taskId, status });
    }
  };

  if (isLoading) return <div className="p-10 text-white">Loading board...</div>;

  return (
    <div className="min-h-screen flex flex-col animate-fade-in bg-background">
      <header className="glass-panel sticky top-0 z-10 px-6 py-4 flex items-center justify-between border-b border-slate-700/50">
        <div className="flex items-center gap-4">
          <Link to="/" className="w-10 h-10 flex items-center justify-center rounded-lg bg-slate-800/50 text-slate-400 hover:text-white hover:bg-slate-700 border border-slate-700 transition-colors">
            <ChevronLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-xl font-bold text-white">{project?.name || 'Project Board'}</h1>
            <p className="text-sm text-slate-400">Manage tasks and progress</p>
          </div>
        </div>
        
        {role !== 'client_user' && (
          <button onClick={() => setIsTaskModalOpen(true)} className="btn-primary flex items-center gap-2">
            <span>+</span> New Task
          </button>
        )}
      </header>

      <main className="flex-1 overflow-x-auto p-6">
        <div className="flex gap-6 min-w-max h-full">
          {COLUMNS.map(column => (
            <div 
              key={column} 
              className="w-80 flex flex-col"
              onDragOver={handleDragOver}
              onDrop={(e) => handleDrop(e, column)}
            >
              <div className="flex items-center justify-between mb-4 px-2">
                <h3 className="font-semibold text-slate-300 capitalize flex items-center gap-2">
                  <div className={`w-2 h-2 rounded-full ${
                    column === 'TODO' ? 'bg-slate-400' : 
                    column === 'IN_PROGRESS' ? 'bg-primary-500' : 'bg-green-500'
                  }`}></div>
                  {column.replace('_', ' ')}
                </h3>
                <span className="text-xs font-medium bg-slate-800 text-slate-400 px-2 py-1 rounded-full">
                  {tasks?.filter((t: any) => t.status === column).length || 0}
                </span>
              </div>
              
              <div className="flex-1 bg-slate-800/20 rounded-2xl p-3 border border-slate-700/30 overflow-y-auto space-y-3">
                {tasks?.filter((t: any) => t.status === column).map((task: any) => (
                  <div 
                    key={task.id}
                    draggable={role !== 'client_user'}
                    onDragStart={(e) => handleDragStart(e, task.id)}
                    onClick={() => setSelectedTaskId(task.id)}
                    className="glass-panel glass-panel-hover p-4 rounded-xl cursor-pointer"
                  >
                    <div className="flex justify-between items-start mb-2">
                      <h4 className="font-medium text-white">{task.title}</h4>
                      {task.is_internal && (
                         <span title="Internal Only"><Lock className="w-3 h-3 text-red-400 mt-1" /></span>
                      )}
                    </div>
                    
                    <div className="flex flex-wrap gap-3 mt-4 text-xs text-slate-400">
                      {task.due_date && (
                        <div className="flex items-center gap-1">
                          <Calendar className="w-3 h-3" />
                          {new Date(task.due_date).toLocaleDateString()}
                        </div>
                      )}
                      <div className="flex items-center gap-1">
                        <MessageSquare className="w-3 h-3" />
                        <span className="opacity-0 group-hover:opacity-100 transition-opacity">Chat</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </main>

      {selectedTaskId && (
        <TaskModal 
          taskId={selectedTaskId} 
          onClose={() => setSelectedTaskId(null)} 
        />
      )}

      {isTaskModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-background/80 backdrop-blur-sm animate-fade-in">
          <div className="glass-panel w-full max-w-md rounded-2xl flex flex-col p-6 shadow-2xl border border-slate-700">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-bold text-white">New Task</h2>
              <button onClick={() => setIsTaskModalOpen(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1">Title</label>
                <input type="text" value={taskTitle} onChange={e => setTaskTitle(e.target.value)} className="input-field" placeholder="E.g. Design Logo" />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1">Description</label>
                <textarea value={taskDesc} onChange={e => setTaskDesc(e.target.value)} className="input-field min-h-[80px]" placeholder="Task details..." />
              </div>
              
              <div className="flex items-center gap-2">
                <input type="checkbox" checked={isInternal} onChange={e => setIsInternal(e.target.checked)} id="isInternal" className="w-4 h-4 rounded border-slate-600 bg-slate-800 text-primary-500 focus:ring-primary-500" />
                <label htmlFor="isInternal" className="text-sm font-medium text-slate-300">Internal Task (Hidden from Client)</label>
              </div>

              <button 
                onClick={() => createTask.mutate()} 
                disabled={!taskTitle || createTask.isPending}
                className="w-full btn-primary py-2 mt-2"
              >
                {createTask.isPending ? 'Creating...' : 'Create Task'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
