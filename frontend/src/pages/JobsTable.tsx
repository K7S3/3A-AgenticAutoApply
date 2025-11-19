import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { jobsApi, applyApi } from '../lib/api'
import { Link } from 'react-router-dom'
import { useState } from 'react'

export default function JobsTable() {
  const userId = 1 // Hardcoded for MVP
  const queryClient = useQueryClient()
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [sourceFilter, setSourceFilter] = useState<string>('')

  const { data: jobs, isLoading } = useQuery({
    queryKey: ['jobs', userId, statusFilter, sourceFilter],
    queryFn: () =>
      jobsApi
        .list(userId, { status: statusFilter || undefined, source: sourceFilter || undefined })
        .then((res) => res.data),
  })

  const autoApplyMutation = useMutation({
    mutationFn: (jobId: number) => applyApi.autoApply(jobId, userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
      alert('Auto-apply started!')
    },
  })

  if (isLoading) {
    return <div className="text-center py-12">Loading jobs...</div>
  }

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Jobs</h2>
        <p className="mt-1 text-sm text-gray-600">
          All discovered jobs from various platforms
        </p>
      </div>

      {/* Filters */}
      <div className="bg-white shadow sm:rounded-lg p-4 mb-6">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Status</label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="mt-1 block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-md"
            >
              <option value="">All</option>
              <option value="discovered">Discovered</option>
              <option value="applied">Applied</option>
              <option value="failed">Failed</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Source</label>
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="mt-1 block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-md"
            >
              <option value="">All</option>
              <option value="linkedin">LinkedIn</option>
              <option value="greenhouse">Greenhouse</option>
            </select>
          </div>
        </div>
      </div>

      {/* Jobs Table */}
      <div className="bg-white shadow overflow-hidden sm:rounded-lg">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Job Title
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Company
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Location
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Source
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {jobs?.map((job) => (
              <tr key={job.id}>
                <td className="px-6 py-4 whitespace-nowrap">
                  <Link
                    to={`/jobs/${job.id}`}
                    className="text-sm font-medium text-blue-600 hover:text-blue-900"
                  >
                    {job.title}
                  </Link>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {job.company}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {job.location || 'Remote'}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {job.source}
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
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
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                  <button
                    onClick={() => autoApplyMutation.mutate(job.id)}
                    disabled={job.status === 'applied'}
                    className="text-blue-600 hover:text-blue-900 mr-4 disabled:text-gray-400"
                  >
                    Auto-Apply
                  </button>
                  <a
                    href={job.job_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-gray-600 hover:text-gray-900"
                  >
                    View
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {jobs?.length === 0 && (
          <div className="text-center py-12 text-gray-500">
            No jobs found. Try discovering new jobs!
          </div>
        )}
      </div>
    </div>
  )
}
