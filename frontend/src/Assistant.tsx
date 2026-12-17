import { dataSource, isDemo } from './data'
import { HttpError } from './data/types'
import type { ExampleReport } from './data/types'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useEffect, useRef, useState } from 'react'

import {
  BrainCircuit,
  Send,
  Database,
  User,
  Trash2,
  LoaderCircle,
  Shield,
  FileText
} from 'lucide-react'



interface Message {
  role: 'user' | 'assistant'
  content: string
  tools?: string[]
  model?: string
  error?: boolean
}



const liveSuggestions = [
  'How many incidents are stored in AEGIS?',
  'How many earthquakes are recorded in California?',
  'What are the three strongest recorded earthquakes?',
  'Summarize weather incidents in Florida.'
]

function Assistant() {

  const [messages, setMessages] = useState<Message[]>([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)

  const [reports, setReports] = useState<ExampleReport[]>([])
  const [reportError, setReportError] = useState('')

  const bottomRef = useRef<HTMLDivElement>(null)
  const busyRef = useRef(false)
  const requestRef = useRef<AbortController | null>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth'
    })
  }, [messages, loading])

  useEffect(() => {
    return () => requestRef.current?.abort()
  }, [])

  useEffect(() => {

    if (!isDemo) return

    dataSource.getExampleReports()
      .then(setReports)
      .catch(() => setReportError(
        'Example reports could not be loaded. Please reload the page.'
      ))

  }, [])

  // Demo mode: show a report that was calculated from the snapshot.
  // Nothing is sent anywhere and no model runs.
  function showReport(report: ExampleReport) {

    setMessages(previous => [
      ...previous,
      { role: 'user', content: report.question },
      {
        role: 'assistant',
        content: report.answer,
        tools: report.basis,
        model: 'Example report calculated from the historical snapshot (no model inference)'
      }
    ])
  }

  const suggestions = isDemo
    ? reports.map(report => report.question)
    : liveSuggestions

  function choose(suggestion: string) {

    if (isDemo) {
      const report = reports.find(item => item.question === suggestion)
      if (report) showReport(report)
      return
    }

    void sendQuestion(suggestion)
  }

  async function sendQuestion(input: string) {

    const text = input.trim()

    if (!text || busyRef.current || text.length > 2000) {
      return
    }

    busyRef.current = true

    const controller = new AbortController()
    requestRef.current = controller

    setQuestion('')
    setLoading(true)

    setMessages(previous => [
      ...previous,
      {
        role: 'user',
        content: text
      }
    ])

    try {

      let data

      try {

        data = await dataSource.askAssistant(
          text,
          messages
            .filter(message => !message.error)
            .slice(-12)
            .map(message => ({
              role: message.role,
              content: message.content.slice(0, 4000)
            })),
          controller.signal
        )

      } catch (requestError) {

        if (!(requestError instanceof HttpError)) {
          throw requestError
        }

  let errorMessage: string

  switch (requestError.status) {

    case 429:
      errorMessage =
        'Request limit reached. AEGIS is currently ' +
        'handling too many requests. Please try again shortly.'
      break

    case 401:
    case 403:
      errorMessage =
        'Access denied. Please verify your authorization ' +
        'and sign in again if necessary.'
      break

    case 413:
      errorMessage =
        'Your request is too large. Try shortening ' +
        'your question or clearing the conversation.'
      break

    case 422:
      errorMessage =
        'Invalid question or conversation history. ' +
        'Please revise your question and try again.'
      break

    case 503:
      errorMessage =
        'The AI assistant is temporarily unavailable. ' +
        'Please try again later.'
      break

    case 502:
    case 504:
      errorMessage =
        'The server connection was interrupted. ' +
        'Please try again shortly.'
      break

    default:
      errorMessage =
        'Unable to complete the analysis. ' +
        'Please try again later.'
  }

  if (!controller.signal.aborted) {

    setMessages(previous => [
      ...previous,
      {
        role: 'assistant',
        content: errorMessage,
        error: true
      }
    ])

  }

  return
}

      if (controller.signal.aborted) return

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: data.answer,
          tools: data.tools_used,
          model: data.model
        }
      ])

    } catch {

      if (!controller.signal.aborted) {

        setMessages(previous => [
          ...previous,
          {
            role: 'assistant',
            content:
              'Unable to complete the analysis. ' +
              'Verify that FastAPI and Ollama are running.',
            error: true
          }
        ])

      }

    } finally {

      busyRef.current = false

      if (!controller.signal.aborted) {
        setLoading(false)
      }

    }
  }

  return (

    <section className="panel assistant-panel">

      <div className="assistant-header">

        <div className="assistant-heading">

          <BrainCircuit size={28} />

          <div>
            <h3>AEGIS Intelligence Assistant</h3>

            <p>
              {isDemo
                ? 'Example reports from the historical snapshot'
                : 'Database-grounded incident analysis'}
            </p>
          </div>

        </div>

        <button
          className="refresh-button"
          disabled={loading}
          onClick={() => {
            setMessages([])
            setQuestion('')
          }}
        >
          <Trash2 size={15} />
          Clear Chat
        </button>

      </div>

      <div className="assistant-model-bar">

        {isDemo ? (
          <>
            <span>EXAMPLE REPORTS</span>

            <strong>No live model in this demo</strong>

            <span>Calculated in your browser from snapshot data</span>
          </>
        ) : (
          <>
            <span>LOCAL AI MODEL</span>

            <strong>Qwen 2.5 7B</strong>

            <span>PostgreSQL Intelligence Tools</span>
          </>
        )}

      </div>

      <div className="assistant-chat">

        {messages.length === 0 && (

          <div className="assistant-welcome">

            <Shield size={48} />

            {isDemo ? (
              <>
                <h2>Example intelligence reports.</h2>

                <p>
                  The full AEGIS deployment answers free-form
                  questions with a locally hosted model that
                  queries PostgreSQL through read-only tools.
                  This public demo does not run a model. Choose
                  a question to view a report calculated from
                  the historical snapshot.
                </p>
              </>
            ) : (
              <>
                <h2>Intelligence at your fingertips.</h2>

                <p>
                  Ask AEGIS to analyze stored incident
                  records, identify regional activity,
                  or retrieve earthquake statistics.
                </p>
              </>
            )}

            {reportError && (
              <div className="error-message">{reportError}</div>
            )}

            <div className="suggestion-grid">

              {suggestions.map(suggestion => (

                <button
                  key={suggestion}
                  disabled={loading}
                  onClick={() => choose(suggestion)}
                >
                  {suggestion}
                </button>

              ))}

            </div>

          </div>

        )}

        {messages.map((message, index) => (

          <div
            key={index}
            className={`chat-message ${message.role}`}
          >

            <div className="chat-avatar">

              {message.role === 'user'
                ? <User size={18} />
                : <BrainCircuit size={18} />}

            </div>

            <div className="chat-message-content">

              <div className="chat-role">
                {message.role === 'user'
                  ? 'YOU'
                  : isDemo
                    ? 'EXAMPLE REPORT'
                    : 'AEGIS INTELLIGENCE'}
              </div>

              <div className={
                message.error
                  ? 'chat-text red'
                  : 'chat-text'
              }>
                
{message.role === 'assistant' && !message.error ? (

  <div className="markdown-content">

    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      skipHtml
      disallowedElements={['img']}
    >
      {message.content}
    </ReactMarkdown>

  </div>

) : (

  message.content

)}

              </div>

              {message.tools &&
                message.tools.length > 0 && (

                <div className="chat-tools">

                  <div className="chat-tools-heading">

                    <Database size={13} />

                    {isDemo
                      ? 'Snapshot data used'
                      : 'Database tools executed'}

                  </div>

                  {[...new Set(message.tools)].map(tool => (

                    <span key={tool}>
                      {tool}
                    </span>

                  ))}

                </div>

              )}

              {message.model && (
                <div className="chat-model">
                  {isDemo ? message.model : `Model: ${message.model}`}
                </div>
              )}

            </div>

          </div>

        ))}

        {loading && (

          <div className="assistant-loading">

            <LoaderCircle
              size={18}
              className="spinning"
            />

            Analyzing incident intelligence...

          </div>

        )}

        <div ref={bottomRef} />

      </div>

      {isDemo ? (

        <div className="assistant-examples">

          <span>
            <FileText size={14} />
            {messages.length
              ? 'View another example report:'
              : 'Free-form questions require the full deployment.'}
          </span>

          {messages.length > 0 && (
            <div className="assistant-example-buttons">
              {reports.map(report => (
                <button
                  key={report.id}
                  className="refresh-button"
                  onClick={() => showReport(report)}
                >
                  {report.question}
                </button>
              ))}
            </div>
          )}

        </div>

      ) : (

      <form
        className="assistant-input"
        onSubmit={event => {
          event.preventDefault()
          void sendQuestion(question)
        }}
      >

        <textarea
          value={question}
          maxLength={2000}
          placeholder="Ask AEGIS about stored incidents..."
          onChange={event =>
            setQuestion(event.target.value)
          }
          onKeyDown={event => {

            if (
              event.key === 'Enter' &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault()
              void sendQuestion(question)
            }

          }}
          aria-label="Ask AEGIS"
        />

        <button
          type="submit"
          disabled={loading || !question.trim()}
          aria-label="Send question"
        >
          <Send size={20} />
        </button>

      </form>

      )}

      <p className="assistant-disclaimer">
        {isDemo
          ? 'Example reports are calculated from historical records. '
          : 'AI-generated analysis may contain errors. Records may be historical. '}
        Not an official emergency response service.
      </p>

    </section>

  )
}

export default Assistant
