import { useQuery } from '@tanstack/react-query'
import { jobsApi } from '../lib/api'
import { Link } from 'react-router-dom'

export default function Home() {
  // For MVP, hardcode user_id = 1
  const userId = 1

  const { data: jobs } = useQuery({
    queryKey: ['jobs', userId],
    queryFn: () => jobsApi.list(userId).then((res) => res.data),
  })

  const discoveredCount = jobs?.filter((j) => j.status === 'discovered').length || 0
  const appliedCount = jobs?.filter((j) => j.status === 'applied').length || 0
  const failedCount = jobs?.filter((j) => j.status === 'failed').length || 0

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
        <p className="mt-1 text-sm text-gray-600">
          Overview of your job search and applications
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-3 mb-8">
        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">
              Jobs Discovered
            </dt>
            <dd className="mt-1 text-3xl font-semibold text-gray-900">
              {discoveredCount}
            </dd>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">
              Applications Submitted
            </dt>
            <dd className="mt-1 text-3xl font-semibold text-green-600">
              {appliedCount}
            </dd>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">
              Failed Applications
            </dt>
            <dd className="mt-1 text-3xl font-semibold text-red-600">
              {failedCount}
            </dd>
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-white shadow sm:rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">
            Quick Actions
          </h3>
          <div className="space-y-3">
            <Link
              to="/jobs"
              className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 mr-3"
            >
              View All Jobs
            </Link>
            <button
              onClick={() => {
                jobsApi.discover(userId)
                  .then(() => alert('Job discovery started!'))
                  .catch((err) => alert('Error: ' + err.message))
              }}
              className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md shadow-sm text-gray-700 bg-white hover:bg-gray-50"
            >
              Discover New Jobs
            </button>
          </div>
        </div>
      </div>

      {/* Recent Jobs */}
      <div className="mt-8 bg-white shadow sm:rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">
            Recent Jobs
          </h3>
          <div className="space-y-4">
            {jobs?.slice(0, 5).map((job) => (
              <Link
                key={job.id}
                to={`/jobs/${job.id}`}
                className="block hover:bg-gray-50 p-4 border border-gray-200 rounded-md"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-medium text-gray-900">
                      {job.title}
                    </h4>
                    <p className="text-sm text-gray-500">
                      {job.company} • {job.location || 'Remote'}
                    </p>
                  </div>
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
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
