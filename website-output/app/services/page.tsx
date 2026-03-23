'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, ChevronDown, ChevronRight, Code, Grid, Layers, List, Server } from 'lucide-react';

export default function ServicesPage() {
  const [activeAccordion, setActiveAccordion] = useState<number | null>(null);

  return (
    <div className="min-h-screen bg-[#080808] text-[#ffffff]">
      <nav className="fixed top-0 left-0 right-0 z-10 flex justify-between p-6 text-[#ffffff] bg-[#080808] border-b border-[rgba(255,255,255,0.08)]">
        <span className="text-2xl font-bold">VOIDAI</span>
        <ul className="flex items-center space-x-6">
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Services
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Pricing
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Blog
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              About
            </a>
          </li>
          <li>
            <a href="#" className="text-[#9ca3af] hover:text-[#ffffff] transition duration-200">
              Contact
            </a>
          </li>
          <li>
            <button className="px-6 py-3 text-[#000000] bg-[#ffffff] rounded-md hover:bg-[#ffffff] transition duration-200">
              Get Template
            </button>
          </li>
        </ul>
      </nav>

      <main className="pt-24">
        <section className="container mx-auto p-6 pt-12 md:p-12">
          <h1 className="text-5xl font-bold text-center mb-6">Services</h1>
          <p className="text-[#9ca3af] text-center mb-12">Our services are designed to help you achieve your goals</p>
        </section>

        <section className="container mx-auto p-6 md:p-12">
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            <div className="bg-[#0f172a] p-6 rounded-md">
              <h2 className="text-3xl font-bold mb-3">AI Development</h2>
              <p className="text-[#9ca3af] mb-6">Our team of experts will help you develop custom AI solutions</p>
              <button className="flex items-center space-x-2 text-[#ffffff] bg-[#080808] border border-[rgba(255,255,255,0.08)] py-2 px-4 rounded-md hover:bg-[#080808] transition duration-200">
                <ArrowRight size={18} />
                <span>Learn More</span>
              </button>
            </div>
            <div className="bg-[#0f172a] p-6 rounded-md">
              <h2 className="text-3xl font-bold mb-3">Machine Learning</h2>
              <p className="text-[#9ca3af] mb-6">We'll help you build and deploy machine learning models</p>
              <button className="flex items-center space-x-2 text-[#ffffff] bg-[#080808] border border-[rgba(255,255,255,0.08)] py-2 px-4 rounded-md hover:bg-[#080808] transition duration-200">
                <ArrowRight size={18} />
                <span>Learn More</span>
              </button>
            </div>
            <div className="bg-[#0f172a] p-6 rounded-md">
              <h2 className="text-3xl font-bold mb-3">Data Science</h2>
              <p className="text-[#9ca3af] mb-6">Our data science team will help you make data-driven decisions</p>
              <button className="flex items-center space-x-2 text-[#ffffff] bg-[#080808] border border-[rgba(255,255,255,0.08)] py-2 px-4 rounded-md hover:bg-[#080808] transition duration-200">
                <ArrowRight size={18} />
                <span>Learn More</span>
              </button>
            </div>
          </div>
        </section>

        <section className="container mx-auto p-6 md:p-12">
          <h2 className="text-4xl font-bold mb-6">How It Works</h2>
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            <div className="bg-[#0f172a] p-6 rounded-md">
              <h3 className="text-2xl font-bold mb-3">Step 1: Discovery</h3>
              <p className="text-[#9ca3af] mb-6">We'll work with you to understand your goals and objectives</p>
              <div className="flex items-center space-x-2 text-[#9ca3af]">
                <Layers size={18} />
                <span>Learn More</span>
              </div>
            </div>
            <div className="bg-[#0f172a] p-6 rounded-md">
              <h3 className="text-2xl font-bold mb-3">Step 2: Development</h3>
              <p className="text-[#9ca3af] mb-6">Our team of experts will develop custom solutions for you</p>
              <div className="flex items-center space-x-2 text-[#9ca3af]">
                <Code size={18} />
                <span>Learn More</span>
              </div>
            </div>
            <div className="bg-[#0f172a] p-6 rounded-md">
              <h3 className="text-2xl font-bold mb-3">Step 3: Deployment</h3>
              <p className="text-[#9ca3af] mb-6">We'll help you deploy and maintain your solutions</p>
              <div className="flex items-center space-x-2 text-[#9ca3af]">
                <Server size={18} />
                <span>Learn More</span>
              </div>
            </div>
          </div>
        </section>

        <section className="container mx-auto p-6 md:p-12">
          <h2 className="text-4xl font-bold mb-6">Frequently Asked Questions</h2>
          <div className="space-y-6">
            {[
              {
                question: 'What is AI development?',
                answer: 'AI development is the process of creating custom AI solutions for businesses and organizations.',
              },
              {
                question: 'How long does it take to develop an AI solution?',
                answer: 'The time it takes to develop an AI solution varies depending on the complexity of the project.',
              },
              {
                question: 'What is machine learning?',
                answer: 'Machine learning is a subset of AI that involves training models to make predictions or decisions.',
              },
            ].map((faq, index) => (
              <div key={index} className="bg-[#0f172a] p-6 rounded-md">
                <button
                  className="flex items-center justify-between w-full text-[#ffffff] bg-[#080808] border border-[rgba(255,255,255,0.08)] py-2 px-4 rounded-md hover:bg-[#080808] transition duration-200"
                  onClick={() => setActiveAccordion(index === activeAccordion ? null : index)}
                >
                  <span>{faq.question}</span>
                  <ChevronDown size={18} className={`transition duration-200 ${activeAccordion === index ? 'rotate-180' : ''}`} />
                </button>
                {activeAccordion === index && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    transition={{ duration: 0.3 }}
                    className="mt-6 text-[#9ca3af]"
                  >
                    {faq.answer}
                  </motion.div>
                )}
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}