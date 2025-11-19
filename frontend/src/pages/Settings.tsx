import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { settingsApi } from '../lib/api'
import { useState } from 'react'

export default function Settings() {
  const userId = 1 // Hardcoded for MVP
  const queryClient = useQueryClient()

  // API Keys state
  const [openaiKey, setOpenaiKey] = useState('')
  const [anthropicKey, setAnthropicKey] = useState('')

  // Credential form state
  const [showCredForm, setShowCredForm] = useState(false)
  const [credProvider, setCredProvider] = useState('')
  const [credUsername, setCredUsername] = useState('')
  const [credPassword, setCredPassword] = useState('')

  // Fetch platforms
  const { data: platforms } = useQuery({
    queryKey: ['platforms'],
    queryFn: () => settingsApi.listPlatforms().then((res) => res.data),
  })

  // Fetch credentials
  const { data: credentials } = useQuery({
    queryKey: ['credentials', userId],
    queryFn: () => settingsApi.listCredentials(userId).then((res) => res.data),
  })

  // Update API keys mutation
  const updateKeysMutation = useMutation({
    mutationFn: () => settingsApi.updateApiKeys(userId, {
      openai_api_key: openaiKey || undefined,
      anthropic_api_key: anthropicKey || undefined,
    }),
    onSuccess: () => {
      alert('API keys updated successfully!')
      setOpenaiKey('')
      setAnthropicKey('')
    },
  })

  // Create credential mutation
  const createCredMutation = useMutation({
    mutationFn: () => settingsApi.createCredential(userId, {
      provider: credProvider,
      username: credUsername,
      password: credPassword,
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credentials'] })
      setShowCredForm(false)
      setCredProvider('')
      setCredUsername('')
      setCredPassword('')
      alert('Credential added successfully!')
    },
  })

  // Delete credential mutation
  const deleteCredMutation = useMutation({
    mutationFn: (credId: number) => settingsApi.deleteCredential(userId, credId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credentials'] })
      alert('Credential deleted')
    },
  })

  // Test credential mutation
  const testCredMutation = useMutation({
    mutationFn: (credId: number) => settingsApi.testCredential(userId, credId),
    onSuccess: (data) => {
      alert(data.data.success ? 'Login successful!' : `Failed: ${data.data.message}`)
    },
  })

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Settings</h2>
        <p className="mt-1 text-sm text-gray-600">
          Configure API keys, job board credentials, and preferences
        </p>
      </div>

      {/* API Keys Section */}
      <div className="bg-white shadow sm:rounded-lg mb-6">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">LLM API Keys</h3>
          <p className="text-sm text-gray-600 mb-4">
            Configure your OpenAI and Anthropic API keys for resume tailoring and question answering.
          </p>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">OpenAI API Key</label>
              <input
                type="password"
                value={openaiKey}
                onChange={(e) => setOpenaiKey(e.target.value)}
                placeholder="sk-..."
                className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              />
              <p className="mt-1 text-xs text-gray-500">
                Used for gpt-4o-mini (cost-optimized)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700">Anthropic API Key</label>
              <input
                type="password"
                value={anthropicKey}
                onChange={(e) => setAnthropicKey(e.target.value)}
                placeholder="sk-ant-..."
                className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              />
              <p className="mt-1 text-xs text-gray-500">
                Used for Claude 3 Haiku (cost-optimized)
              </p>
            </div>

            <button
              onClick={() => updateKeysMutation.mutate()}
              disabled={updateKeysMutation.isPending || (!openaiKey && !anthropicKey)}
              className="inline-flex justify-center py-2 px-4 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:bg-gray-400"
            >
              {updateKeysMutation.isPending ? 'Saving...' : 'Save API Keys'}
            </button>
          </div>
        </div>
      </div>

      {/* Job Board Credentials Section */}
      <div className="bg-white shadow sm:rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-medium text-gray-900">Job Board Credentials</h3>
              <p className="text-sm text-gray-600">
                Add credentials for platforms that require authentication
              </p>
            </div>
            <button
              onClick={() => setShowCredForm(!showCredForm)}
              className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700"
            >
              {showCredForm ? 'Cancel' : '+ Add Credential'}
            </button>
          </div>

          {/* Add Credential Form */}
          {showCredForm && (
            <div className="border rounded-lg p-4 mb-4 bg-gray-50">
              <h4 className="text-sm font-medium text-gray-900 mb-3">Add New Credential</h4>
              <div className="space-y-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700">Platform</label>
                  <select
                    value={credProvider}
                    onChange={(e) => setCredProvider(e.target.value)}
                    className="mt-1 block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-md"
                  >
                    <option value="">Select Platform</option>
                    {platforms?.platforms.map((p: any) => (
                      <option key={p.id} value={p.id}>
                        {p.name} {p.requires_auth && '(requires auth)'}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Username/Email</label>
                  <input
                    type="text"
                    value={credUsername}
                    onChange={(e) => setCredUsername(e.target.value)}
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Password</label>
                  <input
                    type="password"
                    value={credPassword}
                    onChange={(e) => setCredPassword(e.target.value)}
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                  />
                </div>

                <button
                  onClick={() => createCredMutation.mutate()}
                  disabled={!credProvider || !credUsername || !credPassword || createCredMutation.isPending}
                  className="inline-flex justify-center py-2 px-4 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400"
                >
                  {createCredMutation.isPending ? 'Adding...' : 'Add Credential'}
                </button>
              </div>
            </div>
          )}

          {/* Credentials List */}
          <div className="space-y-3">
            {credentials && credentials.length > 0 ? (
              credentials.map((cred: any) => (
                <div key={cred.id} className="border rounded-lg p-4 flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-medium text-gray-900">{cred.provider}</h4>
                    <p className="text-sm text-gray-500">{cred.username}</p>
                    {cred.last_verified_at && (
                      <p className="text-xs text-green-600 mt-1">
                        Last verified: {new Date(cred.last_verified_at).toLocaleDateString()}
                      </p>
                    )}
                  </div>
                  <div className="flex space-x-2">
                    <button
                      onClick={() => testCredMutation.mutate(cred.id)}
                      disabled={testCredMutation.isPending}
                      className="text-sm text-blue-600 hover:text-blue-800"
                    >
                      Test
                    </button>
                    <button
                      onClick={() => deleteCredMutation.mutate(cred.id)}
                      className="text-sm text-red-600 hover:text-red-800"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              ))
            ) : (
              <p className="text-sm text-gray-500">No credentials configured yet.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
