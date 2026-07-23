import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { projectsAPI } from '../api';
import { useAuth } from '../AuthContext';
import { Folder, LogOut, LayoutDashboard, Clock, CheckCircle } from 'lucide-react';

function ProjectCard({ project }: { project: any }) {
  // Fetch dashboard metrics for each project
  const { data: metrics } = useQuery({
    queryKey: ['dashboard', project.id],
    queryFn: () => projectsAPI.getDashboard(project.id)
  });

  return (
    <Link to={`/projects/${project.id}`} className="block">
      <div className="glass-panel glass-panel-hover p-6 rounded-2xl h-full flex flex-col">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-xl bg-primary-600/20 flex items-center justify-center">
            <Folder className="w-5 h-5 text-primary-400" />
          </div>
          <div>
            <h3 className="text-xl font-bold text-white">{project.name}</h3>
            {project.description && (
              <p className="text-sm text-slate-400 line-clamp-1">{project.description}</p>
            )}
          </div>
        </div>

        {metrics && (
          <div className="mt-auto grid grid-cols-2 gap-4 pt-4 border-t border-slate-700/50">
            <div>
              <p className="text-xs text-slate-400 mb-1 flex items-center gap-1">
                <CheckCircle className="w-3 h-3" /> Progress
              </p>
              <div className="flex items-end gap-2">
                <span className="text-lg font-bold text-white">{metrics.done_tasks}</span>
                <span className="text-sm text-slate-500 mb-0.5">/ {metrics.total_tasks}</span>
              </div>
            </div>
            <div>
              <p className="text-xs text-slate-400 mb-1 flex items-center gap-1">
                <Clock className="w-3 h-3" /> Time Logged
              </p>
              <div className="flex items-end gap-2">
                <span className="text-lg font-bold text-white">{metrics.total_hours_logged.toFixed(1)}</span>
                <span className="text-sm text-slate-500 mb-0.5">hrs</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </Link>
  );
}

export default function Dashboard() {
  const { logout, role, tenants, tenantId } = useAuth();
  
  const currentTenantName = tenants.find(t => t.tenant_id === tenantId)?.tenant.name || 'Workspace';

  const { data: projects, isLoading } = useQuery({
    queryKey: ['projects'],
    queryFn: projectsAPI.getProjects
  });

  return (
    <div className="min-h-screen p-6 max-w-7xl mx-auto animate-fade-in">
      <header className="flex items-center justify-between mb-10 glass-panel p-4 rounded-2xl">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-br from-primary-500 to-purple-600 rounded-xl flex items-center justify-center shadow-lg shadow-primary-500/20">
            <LayoutDashboard className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-300">
              {currentTenantName}
            </h1>
            <p className="text-sm text-primary-400 capitalize">{role?.replace('_', ' ')} Portal</p>
          </div>
        </div>
        
        <button onClick={logout} className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors px-4 py-2 bg-slate-800/50 rounded-lg border border-slate-700">
          <LogOut className="w-4 h-4" />
          <span className="text-sm font-medium">Switch Context</span>
        </button>
      </header>

      <main>
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-bold text-white">Active Projects</h2>
          {role !== 'client_user' && (
            <button className="btn-primary text-sm px-4 py-2">+ New Project</button>
          )}
        </div>

        {isLoading ? (
          <div className="text-slate-400">Loading projects...</div>
        ) : projects?.length === 0 ? (
          <div className="glass-panel p-10 rounded-2xl text-center text-slate-400">
            No projects found.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {projects?.map((project: any) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
