import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { tasksAPI } from '../api';
import { useAuth } from '../AuthContext';
import { X, Send, Paperclip, Clock, Lock, CheckCircle, XCircle } from 'lucide-react';

export default function TaskModal({ taskId, onClose }: { taskId: string, onClose: () => void }) {
  const { role } = useAuth();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState('comments'); // comments, files, time
  const [newComment, setNewComment] = useState('');
  const [isInternal, setIsInternal] = useState(false);
  const [timeMinutes, setTimeMinutes] = useState('');
  const [fileName, setFileName] = useState('');

  const { data: comments } = useQuery({ queryKey: ['comments', taskId], queryFn: () => tasksAPI.getComments(taskId) });
  const { data: files } = useQuery({ queryKey: ['files', taskId], queryFn: () => tasksAPI.getFiles(taskId) });
  const { data: timeEntries } = useQuery({ queryKey: ['time', taskId], queryFn: () => tasksAPI.getTime(taskId), enabled: role !== 'client_user' });

  const addComment = useMutation({
    mutationFn: () => tasksAPI.createComment(taskId, { content: newComment, is_internal: isInternal }),
    onSuccess: () => {
      setNewComment('');
      queryClient.invalidateQueries({ queryKey: ['comments', taskId] });
    }
  });

  const addFile = useMutation({
    mutationFn: () => tasksAPI.uploadFile(taskId, { filename: fileName, file_url: "https://example.com/mock.pdf", is_internal: isInternal }),
    onSuccess: () => {
      setFileName('');
      queryClient.invalidateQueries({ queryKey: ['files', taskId] });
    }
  });

  const approveFile = useMutation({
    mutationFn: ({ fileId, status }: { fileId: string, status: string }) => tasksAPI.approveFile(taskId, fileId, status),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['files', taskId] })
  });

  const logTime = useMutation({
    mutationFn: () => tasksAPI.logTime(taskId, { duration_minutes: parseInt(timeMinutes), date: new Date().toISOString().split('T')[0] }),
    onSuccess: () => {
      setTimeMinutes('');
      queryClient.invalidateQueries({ queryKey: ['time', taskId] });
    }
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-background/80 backdrop-blur-sm animate-fade-in">
      <div className="glass-panel w-full max-w-2xl rounded-2xl flex flex-col max-h-[90vh] overflow-hidden border border-slate-700/50 shadow-2xl">
        <header className="px-6 py-4 border-b border-slate-700/50 flex justify-between items-center bg-slate-800/30">
          <h2 className="text-xl font-bold text-white">Task Details</h2>
          <button onClick={onClose} className="p-2 bg-slate-800/50 hover:bg-slate-700 rounded-full text-slate-400 transition-colors">
            <X className="w-5 h-5" />
          </button>
        </header>

        <div className="flex px-6 pt-4 gap-6 border-b border-slate-700/50">
          {['comments', 'files', 'time'].map(tab => (
            (tab === 'time' && role === 'client_user') ? null :
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`pb-3 text-sm font-medium capitalize transition-colors relative ${
                activeTab === tab ? 'text-primary-400' : 'text-slate-400 hover:text-slate-300'
              }`}
            >
              {tab}
              {activeTab === tab && <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary-500 rounded-t-full shadow-[0_-2px_10px_rgba(59,130,246,0.5)]"></div>}
            </button>
          ))}
        </div>

        <main className="flex-1 overflow-y-auto p-6 bg-slate-900/50">
          {activeTab === 'comments' && (
            <div className="flex flex-col h-full space-y-4">
              <div className="flex-1 space-y-4">
                {comments?.length === 0 && <p className="text-slate-500 text-center py-10">No comments yet.</p>}
                {comments?.map((c: any) => (
                  <div key={c.id} className={`p-4 rounded-xl ${c.is_internal ? 'bg-amber-900/10 border border-amber-700/30' : 'bg-slate-800/50 border border-slate-700/50'}`}>
                    <div className="flex items-center gap-2 mb-2">
                      <span className="font-semibold text-white">{c.author?.name || 'User'}</span>
                      {c.is_internal && <span className="text-xs bg-amber-900/50 text-amber-400 px-2 py-0.5 rounded flex items-center gap-1"><Lock className="w-3 h-3"/> Internal</span>}
                    </div>
                    <p className="text-slate-300 text-sm whitespace-pre-wrap">{c.content}</p>
                  </div>
                ))}
              </div>
              <div className="mt-4 pt-4 border-t border-slate-700/50">
                <textarea
                  value={newComment}
                  onChange={(e) => setNewComment(e.target.value)}
                  placeholder="Write a comment..."
                  className="input-field min-h-[80px] mb-3"
                />
                <div className="flex justify-between items-center">
                  {role !== 'client_user' ? (
                    <label className="flex items-center gap-2 text-sm text-slate-400 cursor-pointer">
                      <input type="checkbox" checked={isInternal} onChange={(e) => setIsInternal(e.target.checked)} className="rounded border-slate-600 bg-slate-800 text-primary-500 focus:ring-primary-500 focus:ring-offset-slate-900"/>
                      Internal Only
                    </label>
                  ) : <div></div>}
                  <button 
                    onClick={() => addComment.mutate()}
                    disabled={!newComment || addComment.isPending}
                    className="btn-primary flex items-center gap-2 py-1.5 px-4"
                  >
                    <Send className="w-4 h-4" /> Send
                  </button>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'files' && (
            <div className="space-y-6">
              {role !== 'client_user' && (
                <div className="glass-panel p-4 rounded-xl border border-dashed border-slate-600">
                  <h3 className="text-sm font-semibold text-white mb-3">Attach File (Mock)</h3>
                  <div className="flex gap-3">
                    <input type="text" value={fileName} onChange={e => setFileName(e.target.value)} placeholder="File name (e.g. logo_v2.png)" className="input-field py-1.5" />
                    <button onClick={() => addFile.mutate()} disabled={!fileName} className="btn-primary flex items-center gap-2 py-1.5 px-4 whitespace-nowrap">
                      <Paperclip className="w-4 h-4" /> Attach
                    </button>
                  </div>
                </div>
              )}
              <div className="space-y-3">
                {files?.length === 0 && <p className="text-slate-500 text-center py-10">No files attached.</p>}
                {files?.map((f: any) => (
                  <div key={f.id} className="flex items-center justify-between p-4 glass-panel rounded-xl">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-slate-800 rounded flex items-center justify-center">
                        <Paperclip className="w-5 h-5 text-slate-400" />
                      </div>
                      <div>
                        <p className="font-medium text-white">{f.filename}</p>
                        <span className={`text-xs px-2 py-0.5 rounded ${f.status === 'APPROVED' ? 'bg-green-900/30 text-green-400' : f.status === 'NEEDS_CHANGES' ? 'bg-red-900/30 text-red-400' : 'bg-slate-800 text-slate-400'}`}>
                          {f.status}
                        </span>
                      </div>
                    </div>
                    {role === 'client_user' && f.status === 'PENDING' && (
                      <div className="flex gap-2">
                        <button onClick={() => approveFile.mutate({fileId: f.id, status: 'APPROVED'})} className="p-2 rounded bg-green-900/30 text-green-400 hover:bg-green-900/50" title="Approve">
                          <CheckCircle className="w-5 h-5" />
                        </button>
                        <button onClick={() => approveFile.mutate({fileId: f.id, status: 'NEEDS_CHANGES'})} className="p-2 rounded bg-red-900/30 text-red-400 hover:bg-red-900/50" title="Needs Changes">
                          <XCircle className="w-5 h-5" />
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'time' && role !== 'client_user' && (
            <div className="space-y-6">
              <div className="glass-panel p-4 rounded-xl">
                <h3 className="text-sm font-semibold text-white mb-3">Log Time</h3>
                <div className="flex gap-3">
                  <input type="number" value={timeMinutes} onChange={e => setTimeMinutes(e.target.value)} placeholder="Minutes" className="input-field py-1.5 w-32" />
                  <button onClick={() => logTime.mutate()} disabled={!timeMinutes} className="btn-primary flex items-center gap-2 py-1.5 px-4">
                    <Clock className="w-4 h-4" /> Log
                  </button>
                </div>
              </div>
              <div className="space-y-3">
                {timeEntries?.length === 0 && <p className="text-slate-500 text-center py-10">No time logged yet.</p>}
                {timeEntries?.map((t: any) => (
                  <div key={t.id} className="flex justify-between p-4 glass-panel rounded-xl">
                    <div>
                      <p className="font-medium text-white">{t.duration_minutes} minutes</p>
                      <p className="text-xs text-slate-400">{t.date}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
