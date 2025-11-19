import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { jobsApi } from '../lib/api'
import { format } from 'date-fns'

export default function JobDetail() {
  const { id } = useParams<{ id: string }>()
  const jobId = parseInt(id || '0')

  const { data: job, isLoading } = useQuery({
    queryKey: ['job', jobId],
    queryFn: () => jobsApi.get(jobId).then((res) => res.data),
  })

  const { data: logs } = useQuery({
    queryKey: ['job-logs', jobId],
    queryFn: () => jobsApi.logs(jobId).then((res) => res.data),
  })

  const { data: screenshots } = useQuery({
    queryKey: ['job-screenshots', jobId],
    queryFn: () => jobsApi.screenshots(jobId).then((res) => res.data),
  })

  if (isLoading) {
    return <div className="text-center py-12">Loading job details...</div>
  }

  if (!job) {
    return <div className="text-center py-12">Job not found</div>
  }

  return (
    <div className="px-4 py-6 sm:px-0">
      {/* Job Header */}
      <div className="bg-white shadow sm:rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <h2 className="text-2xl font-bold text-gray-900">{job.title}</h2>
          <p className="mt-1 text-lg text-gray-600">{job.company}</p>
          <div className="mt-4 flex items-center space-x-4">
            <span className="text-sm text-gray-500">{job.location || 'Remote'}</span>
            <span className="text-sm text-gray-500">•</span>
            <span className="text-sm text-gray-500">Source: {job.source}</span>
            <span className="text-sm text-gray-500">•</span>
            <span
              className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                job.status === 'applied'
                  ? 'bg-green-100 text-green-800'
                  : job.status === 'failed'
                  ? 'bg-red-100 text-red-800'
                  : 'bg-gray-100 text-gray-800'
              }`}
            >
              {job.status || 'discovered'}
            </span>
          </div>
          <div className="mt-4">
            <a
              href={job.job_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-600 hover:text-blue-800"
            >
              View Original Posting →
            </a>
          </div>
        </div>
      </div>

      {/* Job Description */}
      <div className="bg-white shadow sm:rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Job Description</h3>
          <div className="prose max-w-none text-gray-700">
            {job.description || 'No description available.'}
          </div>
        </div>
      </div>

      {/* Application Logs */}
      {logs && logs.length > 0 && (
        <div className="bg-white shadow sm:rounded-lg mb-6">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Application Logs</h3>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {logs.map((log: any) => (
                <div
                  key={log.id}
                  className={`p-3 rounded border ${
                    log.level === 'error'
                      ? 'bg-red-50 border-red-200'
                      : log.level === 'warning'
                      ? 'bg-yellow-50 border-yellow-200'
                      : 'bg-gray-50 border-gray-200'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <p className="text-sm text-gray-900">{log.message}</p>
                    <span className="text-xs text-gray-500 ml-4">
                      {format(new Date(log.timestamp), 'MMM d, HH:mm:ss')}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Screenshots */}
      {screenshots && screenshots.length > 0 && (
        <div className="bg-white shadow sm:rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Screenshots</h3>
            <div className="grid grid-cols-2 gap-4">
              {screenshots.map((screenshot: any) => (
                <div key={screenshot.id} className="border rounded p-2">
                  <p className="text-sm font-medium text-gray-700 mb-2">{screenshot.stage}</p>
                  <p className="text-xs text-gray-500">
                    Path: {screenshot.file_path}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
