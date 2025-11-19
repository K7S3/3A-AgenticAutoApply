import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { usersApi, resumesApi } from '../lib/api'
import { useState } from 'react'

export default function Profile() {
  const userId = 1 // Hardcoded for MVP
  const queryClient = useQueryClient()
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [resumeName, setResumeName] = useState('')

  const { data: user } = useQuery({
    queryKey: ['user', userId],
    queryFn: () => usersApi.get(userId).then((res) => res.data),
  })

  const { data: resumes } = useQuery({
    queryKey: ['resumes', userId],
    queryFn: () => resumesApi.list(userId).then((res) => res.data),
  })

  const uploadMutation = useMutation({
    mutationFn: () => {
      if (!selectedFile) throw new Error('No file selected')
      return resumesApi.upload(userId, resumeName || selectedFile.name, selectedFile)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resumes'] })
      setSelectedFile(null)
      setResumeName('')
      alert('Resume uploaded successfully!')
    },
  })

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Profile</h2>
        <p className="mt-1 text-sm text-gray-600">
          Manage your profile and resumes
        </p>
      </div>

      {/* User Info */}
      <div className="bg-white shadow sm:rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">User Information</h3>
          {user && (
            <dl className="grid grid-cols-1 gap-x-4 gap-y-6 sm:grid-cols-2">
              <div>
                <dt className="text-sm font-medium text-gray-500">Name</dt>
                <dd className="mt-1 text-sm text-gray-900">{user.name}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Email</dt>
                <dd className="mt-1 text-sm text-gray-900">{user.email}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Phone</dt>
                <dd className="mt-1 text-sm text-gray-900">{user.phone || 'Not set'}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Location</dt>
                <dd className="mt-1 text-sm text-gray-900">{user.location || 'Not set'}</dd>
              </div>
            </dl>
          )}
        </div>
      </div>

      {/* Resumes */}
      <div className="bg-white shadow sm:rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Resumes</h3>
          <div className="space-y-4 mb-6">
            {resumes?.map((resume) => (
              <div key={resume.id} className="border rounded-lg p-4 flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-medium text-gray-900">{resume.name}</h4>
                  <p className="text-xs text-gray-500">Type: {resume.file_type || 'unknown'}</p>
                </div>
                {resume.is_default && (
                  <span className="px-2 py-1 text-xs font-semibold bg-blue-100 text-blue-800 rounded">
                    Default
                  </span>
                )}
              </div>
            ))}
            {(!resumes || resumes.length === 0) && (
              <p className="text-sm text-gray-500">No resumes uploaded yet.</p>
            )}
          </div>

          {/* Upload Resume */}
          <div className="border-t pt-4">
            <h4 className="text-sm font-medium text-gray-900 mb-3">Upload New Resume</h4>
            <div className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700">Resume Name</label>
                <input
                  type="text"
                  value={resumeName}
                  onChange={(e) => setResumeName(e.target.value)}
                  placeholder="e.g., Software Engineer Resume"
                  className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700">File</label>
                <input
                  type="file"
                  accept=".pdf,.doc,.docx"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                  className="mt-1 block w-full text-sm text-gray-500
                    file:mr-4 file:py-2 file:px-4
                    file:rounded-md file:border-0
                    file:text-sm file:font-semibold
                    file:bg-blue-50 file:text-blue-700
                    hover:file:bg-blue-100"
                />
              </div>
              <button
                onClick={() => uploadMutation.mutate()}
                disabled={!selectedFile || uploadMutation.isPending}
                className="inline-flex justify-center py-2 px-4 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:bg-gray-400"
              >
                {uploadMutation.isPending ? 'Uploading...' : 'Upload Resume'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Job Preferences */}
      <div className="bg-white shadow sm:rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Job Search Preferences</h3>
          <p className="text-sm text-gray-500">
            Configure your job search preferences (roles, locations, keywords, etc.)
          </p>
          <p className="text-sm text-gray-500 mt-2">
            <em>Edit functionality coming soon...</em>
          </p>
        </div>
      </div>
    </div>
  )
}
