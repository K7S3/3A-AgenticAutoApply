import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { jobsApi, analyticsApi, settingsApi } from '../lib/api'
import { Link } from 'react-router-dom'
import { useState } from 'react'
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

export default function Home() {
  const userId = 1 // Hardcoded for MVP
  const queryClient = useQueryClient()

  // Search controls state
  const [keywords, setKeywords] = useState<string[]>([])
  const [keywordInput, setKeywordInput] = useState('')
  const [location, setLocation] = useState('')
  const [salaryMin, setSalaryMin] = useState(0)
  const [salaryMax, setSalaryMax] = useState(200000)
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>([])

  // Fetch data
  const { data: stats } = useQuery({
    queryKey: ['analytics-stats', userId],
    queryFn: () => analyticsApi.getStats(userId).then((res) => res.data),
  })

  const { data: applicationsOverTime } = useQuery({
    queryKey: ['analytics-applications', userId],
    queryFn: () => analyticsApi.getApplicationsOverTime(userId, 30).then((res) => res.data),
  })

  const { data: platformPerformance } = useQuery({
    queryKey: ['analytics-platform', userId],
    queryFn: () => analyticsApi.getPlatformPerformance(userId).then((res) => res.data),
  })

  const { data: statusDist} = useQuery({
    queryKey: ['analytics-status', userId],
    queryFn: () => analyticsApi.getStatusDistribution(userId).then((res) => res.data),
  })

  const { data: platforms } = useQuery({
    queryKey: ['platforms'],
    queryFn: () => settingsApi.listPlatforms().then((res) => res.data),
  })

  const { data: recentActivity } = useQuery({
    queryKey: ['analytics-activity', userId],
    queryFn: () => analyticsApi.getRecentActivity(userId, 5).then((res) => res.data),
  })

  // Discover jobs mutation
  const discoverMutation = useMutation({
    mutationFn: () => jobsApi.discover(userId, selectedPlatforms.length > 0 ? selectedPlatforms : undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] })
      queryClient.invalidateQueries({ queryKey: ['analytics-stats'] })
      alert('Job discovery started! Check the Jobs page in a few moments.')
    },
  })

  // Handle keyword add
  const addKeyword = () => {
    if (keywordInput && !keywords.includes(keywordInput)) {
      setKeywords([...keywords, keywordInput])
      setKeywordInput('')
    }
  }

  // Handle keyword remove
  const removeKeyword = (kw: string) => {
    setKeywords(keywords.filter(k => k !== kw))
  }

  // Toggle platform selection
  const togglePlatform = (platformId: string) => {
    if (selectedPlatforms.includes(platformId)) {
      setSelectedPlatforms(selectedPlatforms.filter(p => p !== platformId))
    } else {
      setSelectedPlatforms([...selectedPlatforms, platformId])
    }
  }

  // Chart colors
  const COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899']

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
        <p className="mt-1 text-sm text-gray-600">
          Overview and job search controls
        </p>
      </div>

      {/* Search Controls */}
      <div className="bg-white shadow sm:rounded-lg p-6 mb-8">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Job Search</h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          {/* Keywords */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Keywords / Roles</label>
            <div className="flex gap-2 mb-2">
              <input
                type="text"
                value={keywordInput}
                onChange={(e) => setKeywordInput(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && addKeyword()}
                placeholder="e.g., Software Engineer, Python"
                className="flex-1 px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              />
              <button
                onClick={addKeyword}
                className="px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
              >
                Add
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {keywords.map((kw) => (
                <span key={kw} className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-blue-100 text-blue-800">
                  {kw}
                  <button onClick={() => removeKeyword(kw)} className="ml-2 text-blue-600 hover:text-blue-800">×</button>
                </span>
              ))}
            </div>
          </div>

          {/* Location */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Location</label>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="e.g., San Francisco, Remote"
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            />
          </div>
        </div>

        {/* Salary Range */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Salary Range: ${(salaryMin / 1000).toFixed(0)}K - ${(salaryMax / 1000).toFixed(0)}K
          </label>
          <div className="flex gap-4">
            <input
              type="range"
              min="0"
              max="500000"
              step="10000"
              value={salaryMin}
              onChange={(e) => setSalaryMin(parseInt(e.target.value))}
              className="flex-1"
            />
            <input
              type="range"
              min="0"
              max="500000"
              step="10000"
              value={salaryMax}
              onChange={(e) => setSalaryMax(parseInt(e.target.value))}
              className="flex-1"
            />
          </div>
        </div>

        {/* Platform Selection */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">Platforms (select to search specific platforms)</label>
          <div className="flex flex-wrap gap-2">
            {platforms?.platforms.map((platform: any) => (
              <button
                key={platform.id}
                onClick={() => togglePlatform(platform.id)}
                className={`px-4 py-2 rounded-md text-sm font-medium ${
                  selectedPlatforms.includes(platform.id)
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                {platform.name}
                {platform.status === 'beta' && <span className="ml-1 text-xs">(β)</span>}
                {platform.status === 'planned' && <span className="ml-1 text-xs">(planned)</span>}
              </button>
            ))}
          </div>
          {selectedPlatforms.length === 0 && (
            <p className="text-xs text-gray-500 mt-1">No platforms selected - will search all available platforms</p>
          )}
        </div>

        {/* Search Button */}
        <button
          onClick={() => discoverMutation.mutate()}
          disabled={discoverMutation.isPending}
          className="w-full md:w-auto px-6 py-3 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:bg-gray-400"
        >
          {discoverMutation.isPending ? 'Searching...' : '🔍 Discover Jobs'}
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Total Jobs</dt>
            <dd className="mt-1 text-3xl font-semibold text-gray-900">{stats?.total_jobs || 0}</dd>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Applied</dt>
            <dd className="mt-1 text-3xl font-semibold text-green-600">{stats?.total_applied || 0}</dd>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Failed</dt>
            <dd className="mt-1 text-3xl font-semibold text-red-600">{stats?.total_failed || 0}</dd>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <dt className="text-sm font-medium text-gray-500 truncate">Success Rate</dt>
            <dd className="mt-1 text-3xl font-semibold text-blue-600">{stats?.success_rate || 0}%</dd>
          </div>
        </div>
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Applications Over Time */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Applications Over Time (30 days)</h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={applicationsOverTime?.data || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" tick={{fontSize: 12}} />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="count" stroke="#3B82F6" strokeWidth={2} name="Jobs Discovered" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Status Distribution */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Status Distribution</h3>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie
                data={statusDist?.data || []}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={(entry) => `${entry.label}: ${entry.count}`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="count"
              >
                {(statusDist?.data || []).map((entry: any, index: number) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Platform Performance */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Platform Performance</h3>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={platformPerformance?.data || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="platform" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="applied" fill="#10B981" name="Applied" />
              <Bar dataKey="failed" fill="#EF4444" name="Failed" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Recent Activity */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Recent Activity</h3>
          <div className="space-y-3">
            {recentActivity?.activity && recentActivity.activity.length > 0 ? (
              recentActivity.activity.map((item: any) => (
                <Link
                  key={item.id}
                  to={`/jobs/${item.id}`}
                  className="block p-3 hover:bg-gray-50 rounded border border-gray-200"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">{item.title}</p>
                      <p className="text-sm text-gray-500">{item.company}</p>
                    </div>
                    <span className={`ml-2 px-2 py-1 text-xs font-semibold rounded-full ${
                      item.status === 'applied' ? 'bg-green-100 text-green-800' :
                      item.status === 'failed' ? 'bg-red-100 text-red-800' :
                      'bg-gray-100 text-gray-800'
                    }`}>
                      {item.status}
                    </span>
                  </div>
                </Link>
              ))
            ) : (
              <p className="text-sm text-gray-500">No recent activity</p>
            )}
          </div>
          <Link to="/jobs" className="block mt-4 text-sm text-blue-600 hover:text-blue-800">
            View all jobs →
          </Link>
        </div>
      </div>
    </div>
  )
}
